"""
ARGUS Missed-Ring Diagnosis
============================
For each ground-truth fraud ring that was NOT detected by the baseline
(i.e., no predicted cluster matched it with IoU >= threshold), inspect
the ring's actual properties to understand why it was missed.

Reports: ring size, number of shared identifier types, which types were
shared, identifier sharing density (edges / max_possible_edges), and
the highest risk score assigned to any community containing a ring member.

Usage
-----
    python scripts/diagnose_missed_rings.py

Output
------
Prints analysis table to stdout and writes outputs/missed_ring_analysis.csv
"""

import csv
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg
from evaluation.metrics import match_clusters_to_rings

SCORE_THRESHOLD = 0.50


def main() -> None:
    if not cfg.BASELINE_RESULTS_JSON.exists():
        raise FileNotFoundError(f"Run pipeline first: {cfg.BASELINE_RESULTS_JSON}")
    if not cfg.RING_LABELS_CSV.exists():
        raise FileNotFoundError(f"Run pipeline first: {cfg.RING_LABELS_CSV}")
    if not cfg.EDGES_RAW_CSV.exists():
        raise FileNotFoundError(f"Run pipeline first: {cfg.EDGES_RAW_CSV}")

    with open(cfg.BASELINE_RESULTS_JSON) as f:
        clusters = json.load(f)

    labels = pd.read_csv(cfg.RING_LABELS_CSV)
    edges = pd.read_csv(cfg.EDGES_RAW_CSV)
    accounts = pd.read_csv(cfg.ACCOUNTS_CSV)

    # Match clusters to rings at our target threshold
    match_result = match_clusters_to_rings(
        clusters,
        ring_labels_csv=cfg.RING_LABELS_CSV,
        score_threshold=SCORE_THRESHOLD,
    )

    matched_ring_ids: set[int] = {
        pair["matched_ring_id"] for pair in match_result["matched_pairs"]
    }
    all_ring_ids: set[int] = set(labels["ring_id"].unique().tolist())
    missed_ring_ids = all_ring_ids - matched_ring_ids

    print(f"\nAt threshold={SCORE_THRESHOLD}: {len(matched_ring_ids)} rings matched, "
          f"{len(missed_ring_ids)} rings missed\n")

    # Build a mapping: account_id -> ring_id
    acc_to_ring = dict(zip(labels["account_id"], labels["ring_id"]))
    # Build a mapping: ring_id -> set of member account_ids
    ring_to_members: dict[int, set[int]] = {}
    for _, row in labels.iterrows():
        ring_to_members.setdefault(int(row["ring_id"]), set()).add(int(row["account_id"]))

    # For each missed ring, find the best (highest) risk score of any community
    # containing ANY of its members
    community_member_sets = {c["community_id"]: set(c["members"]) for c in clusters}
    community_scores = {c["community_id"]: c["risk_score"] for c in clusters}

    rows = []
    for ring_id in sorted(missed_ring_ids):
        members = ring_to_members[ring_id]

        # Shared-identifier analysis: filter edges to only ring members
        ring_edges = edges[
            edges["account_a"].isin(members) & edges["account_b"].isin(members)
        ]

        shared_types = ring_edges["edge_type"].unique().tolist()
        n_edges = len(ring_edges)
        ring_size = len(members)
        max_possible_edges = ring_size * (ring_size - 1) / 2 if ring_size > 1 else 1
        edge_density = round(n_edges / max_possible_edges, 4) if max_possible_edges > 0 else 0.0

        # Highest score of any cluster overlapping this ring
        best_score = 0.0
        best_comm_id = None
        for comm_id, comm_members in community_member_sets.items():
            overlap = len(members & comm_members)
            if overlap > 0:
                s = community_scores[comm_id]
                if s > best_score:
                    best_score = s
                    best_comm_id = comm_id

        rows.append({
            "ring_id": ring_id,
            "ring_size": ring_size,
            "num_shared_ident_types": len(shared_types),
            "shared_ident_types": "|".join(sorted(shared_types)) if shared_types else "NONE",
            "intra_ring_edges": n_edges,
            "edge_density": edge_density,
            "best_overlapping_cluster_score": round(best_score, 4),
            "best_overlapping_cluster_id": best_comm_id if best_comm_id is not None else "none",
        })

    # Print table
    hdr = f"{'Ring':>6} {'Size':>5} {'#Types':>6} {'Types':<30} {'Edges':>6} {'Density':>8} {'Best Score':>11}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        print(
            f"{r['ring_id']:>6} {r['ring_size']:>5} {r['num_shared_ident_types']:>6} "
            f"{r['shared_ident_types']:<30} {r['intra_ring_edges']:>6} "
            f"{r['edge_density']:>8.4f} {r['best_overlapping_cluster_score']:>11.4f}"
        )

    # Aggregate findings
    print("\n--- Aggregate Findings ---")
    sizes = [r["ring_size"] for r in rows]
    densities = [r["edge_density"] for r in rows]
    type_counts = [r["num_shared_ident_types"] for r in rows]
    no_edges = sum(1 for r in rows if r["intra_ring_edges"] == 0)
    print(f"Missed ring size:     min={min(sizes)}, max={max(sizes)}, avg={sum(sizes)/len(sizes):.1f}")
    print(f"Edge density:         min={min(densities):.4f}, max={max(densities):.4f}, avg={sum(densities)/len(densities):.4f}")
    print(f"Shared ident types:   min={min(type_counts)}, max={max(type_counts)}, avg={sum(type_counts)/len(type_counts):.1f}")
    print(f"Rings with 0 intra-ring edges (completely invisible): {no_edges}")
    print(f"Rings with best cluster score < 0.50: {sum(1 for r in rows if r['best_overlapping_cluster_score'] < 0.50)}")

    # Distribution of shared types
    from collections import Counter
    type_dist = Counter(r["num_shared_ident_types"] for r in rows)
    print(f"Shared type count distribution: {dict(sorted(type_dist.items()))}")

    # Save CSV
    out_path = cfg.OUTPUTS_DIR / "missed_ring_analysis.csv"
    with open(out_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nAnalysis saved to: {out_path}")


if __name__ == "__main__":
    main()
