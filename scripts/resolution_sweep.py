"""
ARGUS Resolution Sweep
======================
Runs Louvain community detection across a range of resolution values on the
already-built graph (outputs/graph.gpickle) and reports precision/recall/F1
at each (resolution, threshold) pair.

Usage
-----
    python scripts/resolution_sweep.py

Output
------
Prints a table to stdout and writes outputs/resolution_sweep.csv
"""

import csv
import json
import sys
from pathlib import Path

import community as community_louvain
import networkx as nx

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg
from data.graph_builder import load_graph
from evaluation.metrics import match_clusters_to_rings
from detection.baseline import _compute_community_features, _score_community, _extract_evidence

import logging
logging.basicConfig(level=logging.WARNING, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


RESOLUTIONS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]
PRECISION_FLOOR = 0.90  # We require precision >= this at threshold 0.50


def _run_louvain_at_resolution(G: nx.Graph, resolution: float) -> list[dict]:
    """Run Louvain at a given resolution and return scored community list."""
    non_isolated = [n for n, d in G.degree() if d > 0]
    subG = G.subgraph(non_isolated).copy()

    partition = community_louvain.best_partition(
        subG,
        weight="weight",
        resolution=resolution,
        random_state=cfg.LOUVAIN_SEED,
    )

    community_map: dict[int, list[int]] = {}
    for account_id, comm_id in partition.items():
        community_map.setdefault(comm_id, []).append(account_id)

    results: list[dict] = []
    for comm_id, members in community_map.items():
        if len(members) < cfg.MIN_CLUSTER_SIZE:
            continue
        features = _compute_community_features(comm_id, members, G)
        score = _score_community(features)
        evidence = _extract_evidence(members, G)
        results.append({
            "community_id": comm_id,
            "members": sorted(members),
            "size": len(members),
            "risk_score": score,
            "features": features,
            "evidence": evidence[:20],
        })

    results.sort(key=lambda x: x["risk_score"], reverse=True)
    return results


def main() -> None:
    if not cfg.GRAPH_PICKLE.exists():
        raise FileNotFoundError(
            f"Graph not found at {cfg.GRAPH_PICKLE}. Run: python run_pipeline.py --stage graph"
        )
    if not cfg.RING_LABELS_CSV.exists():
        raise FileNotFoundError(
            f"Ring labels not found at {cfg.RING_LABELS_CSV}. Run: python run_pipeline.py --stage data"
        )

    print(f"Loading graph from {cfg.GRAPH_PICKLE} ...")
    G = load_graph(cfg.GRAPH_PICKLE)

    rows: list[dict] = []
    print(f"\n{'Resolution':>12} {'Threshold':>10} {'Flagged':>8} {'Prec':>7} {'Recall':>7} {'F1':>7} {'TP':>5} {'FP':>5} {'FN':>5}")
    print("-" * 75)

    best_config: dict | None = None
    best_f1_at_floor = -1.0

    for resolution in RESOLUTIONS:
        print(f"  resolution={resolution:.2f} — running Louvain ...", end=" ", flush=True)
        clusters = _run_louvain_at_resolution(G, resolution)
        print(f"got {len(clusters)} communities above min_size")

        for threshold in cfg.EVAL_THRESHOLDS:
            m = match_clusters_to_rings(
                clusters,
                ring_labels_csv=cfg.RING_LABELS_CSV,
                score_threshold=threshold,
            )
            row = {
                "resolution": resolution,
                "threshold": threshold,
                "flagged_clusters": m["num_flagged_clusters"],
                "precision": m["precision"],
                "recall": m["recall"],
                "f1": m["f1"],
                "true_positives": m["true_positives"],
                "false_positives": m["false_positives"],
                "false_negatives": m["false_negatives"],
            }
            rows.append(row)
            print(
                f"  {resolution:>12.2f} {threshold:>10.2f} {m['num_flagged_clusters']:>8d} "
                f"{m['precision']:>7.3f} {m['recall']:>7.3f} {m['f1']:>7.3f} "
                f"{m['true_positives']:>5d} {m['false_positives']:>5d} {m['false_negatives']:>5d}"
            )

            # Track best: threshold=0.50, precision>=floor, maximise recall
            if (
                abs(threshold - 0.50) < 0.01
                and m["precision"] >= PRECISION_FLOOR
                and m["f1"] > best_f1_at_floor
            ):
                best_f1_at_floor = m["f1"]
                best_config = {"resolution": resolution, **row}

    # --- Save CSV ---
    out_csv = cfg.OUTPUTS_DIR / "resolution_sweep.csv"
    fieldnames = list(rows[0].keys())
    with open(out_csv, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSweep results saved to: {out_csv}")

    # --- Report best ---
    print(f"\nPrecision floor: >= {PRECISION_FLOOR:.0%} at threshold=0.50")
    if best_config:
        print(
            f"Best config: resolution={best_config['resolution']:.2f} → "
            f"precision={best_config['precision']:.3f}, "
            f"recall={best_config['recall']:.3f}, "
            f"F1={best_config['f1']:.3f}"
        )
    else:
        print("No configuration met the precision floor at threshold=0.50.")


if __name__ == "__main__":
    main()
