"""
ARGUS Baseline: Louvain Community Detection + Risk Scorer
===========================================================
Runs Louvain community detection on the shared-identifier graph, extracts
per-community risk features, and scores each community with a configurable
weighted-sum scorer.

Output
------
baseline_results.json — list of community dicts, sorted by risk_score desc:
    {
        community_id, members, size, risk_score,
        features: {...},
        evidence: [list of shared-identifier edge descriptions]
    }
"""

import json
import logging
import sys
from pathlib import Path

import community as community_louvain  # python-louvain
import networkx as nx
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg
from data.graph_builder import load_graph

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Community Feature Extraction
# ---------------------------------------------------------------------------

def _compute_community_features(
    community_id: int,
    members: list[int],
    G: nx.Graph,
) -> dict:
    """
    Extract risk-relevant features for a single community.

    Features
    --------
    density              : edge density of the induced subgraph
    avg_refund_rate      : mean refund rate across members
    avg_promo_usage_rate : mean promo usage rate across members
    avg_transaction_velocity : mean tx velocity across members
    young_account_fraction   : fraction of accounts < 180 days old
    edge_type_diversity      : number of distinct edge types linking members
    avg_order_value          : mean AOV across members
    size                     : number of members
    """
    sub = G.subgraph(members)
    node_data = [G.nodes[n] for n in members]

    density = nx.density(sub) if len(members) > 1 else 0.0

    refund_rates = [d["refund_rate"] for d in node_data]
    promo_rates = [d["promo_usage_rate"] for d in node_data]
    velocities = [d["transaction_velocity"] for d in node_data]
    ages = [d["account_age_days"] for d in node_data]
    aovs = [d["avg_order_value"] for d in node_data]

    young_fraction = sum(1 for a in ages if a < 180) / len(ages)

    # Collect all edge types within the community
    edge_types_seen: set[str] = set()
    for u, v, data in sub.edges(data=True):
        edge_types_seen.update(data.get("edge_types", []))

    return {
        "density": round(density, 4),
        "avg_refund_rate": round(float(np.mean(refund_rates)), 4),
        "avg_promo_usage_rate": round(float(np.mean(promo_rates)), 4),
        "avg_transaction_velocity": round(float(np.mean(velocities)), 3),
        "young_account_fraction": round(young_fraction, 4),
        "edge_type_diversity": round(len(edge_types_seen) / len(cfg.EDGE_WEIGHTS), 4),
        "avg_order_value": round(float(np.mean(aovs)), 2),
        "size": len(members),
    }


def _score_community(features: dict) -> float:
    """
    Compute a 0–1 risk score from community features using a weighted sum.

    Each feature is normalised to a [0, 1] scale before weighting:
    - density               → already in [0, 1]
    - avg_refund_rate       → divide by 1.0 (already rate)
    - avg_promo_usage_rate  → divide by 1.0 (already rate)
    - avg_transaction_velocity → normalize against 3× legit mean
    - young_account_fraction   → already in [0, 1]
    - edge_type_diversity      → already in [0, 1]
    """
    velocity_norm_ceiling = cfg.LEGIT_TX_VELOCITY_MEAN * cfg.RING_VELOCITY_MULTIPLIER * 1.5

    normalised = {
        "density": features["density"],
        "avg_refund_rate": min(features["avg_refund_rate"] / 1.0, 1.0),
        "avg_promo_usage_rate": min(features["avg_promo_usage_rate"] / 1.0, 1.0),
        "avg_transaction_velocity": min(
            features["avg_transaction_velocity"] / velocity_norm_ceiling, 1.0
        ),
        "young_account_fraction": features["young_account_fraction"],
        "edge_type_diversity": features["edge_type_diversity"],
    }

    score = sum(
        cfg.SCORER_WEIGHTS[key] * normalised[key]
        for key in cfg.SCORER_WEIGHTS
    )
    return round(min(score, 1.0), 4)


# ---------------------------------------------------------------------------
# Evidence Extraction
# ---------------------------------------------------------------------------

def _extract_evidence(members: list[int], G: nx.Graph) -> list[dict]:
    """
    Return a human-readable list of shared-identifier relationships
    within the community — the "why we flagged this" evidence trail.

    Each entry describes one (account_a, account_b, edge_type, weight) link.
    Sorted by weight descending (strongest evidence first).
    """
    sub = G.subgraph(members)
    evidence = []
    for u, v, data in sub.edges(data=True):
        evidence.append(
            {
                "account_a": u,
                "account_b": v,
                "shared_identifiers": data.get("edge_types", []),
                "combined_weight": round(data.get("weight", 0.0), 3),
            }
        )
    return sorted(evidence, key=lambda x: x["combined_weight"], reverse=True)


# ---------------------------------------------------------------------------
# Main Detection Pipeline
# ---------------------------------------------------------------------------

def run_baseline(
    graph_path: Path = cfg.GRAPH_PICKLE,
    output_path: Path = cfg.BASELINE_RESULTS_JSON,
    min_cluster_size: int = cfg.MIN_CLUSTER_SIZE,
) -> list[dict]:
    """
    Full Louvain baseline pipeline.

    Strategy
    --------
    1. Load graph
    2. Extract the non-isolated subgraph (accounts with at least 1 edge)
    3. Run Louvain community detection on the subgraph
    4. Filter communities smaller than *min_cluster_size*
    5. Extract features and score each community
    6. Sort by risk_score descending
    7. Write results to *output_path*

    Working on the non-isolated subgraph is critical: with 50K accounts and
    only ~1.2% fraud, the vast majority of accounts are singletons (zero shared
    identifiers). Including them in Louvain causes the algorithm to lump huge
    numbers of legitimate accounts together, diluting the fraud signal.

    Returns
    -------
    List of community dicts sorted by risk_score descending.
    """
    log.info("Loading graph from %s ...", graph_path)
    G = load_graph(graph_path)

    # --- Extract non-isolated subgraph ---
    non_isolated_nodes = [n for n, d in G.degree() if d > 0]
    log.info(
        "Non-isolated nodes: %d / %d (%.1f%% of total)",
        len(non_isolated_nodes),
        G.number_of_nodes(),
        100.0 * len(non_isolated_nodes) / G.number_of_nodes(),
    )
    subG = G.subgraph(non_isolated_nodes).copy()
    log.info(
        "Subgraph: %d nodes, %d edges, %d connected components",
        subG.number_of_nodes(),
        subG.number_of_edges(),
        nx.number_connected_components(subG),
    )

    log.info(
        "Running Louvain community detection (resolution=%.2f) ...",
        cfg.LOUVAIN_RESOLUTION,
    )
    partition = community_louvain.best_partition(
        subG,
        weight="weight",
        resolution=cfg.LOUVAIN_RESOLUTION,
        random_state=cfg.LOUVAIN_SEED,
    )

    # Invert partition: community_id → list of member account IDs
    community_map: dict[int, list[int]] = {}
    for account_id, comm_id in partition.items():
        community_map.setdefault(comm_id, []).append(account_id)

    log.info("Detected %d raw communities.", len(community_map))

    # --- Filter, score, and build results ---
    results: list[dict] = []
    skipped_small = 0

    for comm_id, members in community_map.items():
        if len(members) < min_cluster_size:
            skipped_small += 1
            continue

        features = _compute_community_features(comm_id, members, G)
        score = _score_community(features)
        evidence = _extract_evidence(members, G)

        results.append(
            {
                "community_id": comm_id,
                "members": sorted(members),
                "size": len(members),
                "risk_score": score,
                "features": features,
                "evidence": evidence[:20],  # cap to top-20 links for readability
            }
        )

    log.info(
        "Scored %d communities (skipped %d with size < %d).",
        len(results),
        skipped_small,
        min_cluster_size,
    )

    # Sort by risk score descending
    results.sort(key=lambda x: x["risk_score"], reverse=True)

    # --- Save ---
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    log.info("Baseline results saved to %s", output_path)

    # Quick summary
    high_risk = sum(1 for r in results if r["risk_score"] >= cfg.VIZ_HIGH_RISK_THRESHOLD)
    med_risk = sum(
        1 for r in results
        if cfg.VIZ_MEDIUM_RISK_THRESHOLD <= r["risk_score"] < cfg.VIZ_HIGH_RISK_THRESHOLD
    )
    log.info(
        "Risk breakdown: %d high (≥%.2f), %d medium, %d low",
        high_risk,
        cfg.VIZ_HIGH_RISK_THRESHOLD,
        med_risk,
        len(results) - high_risk - med_risk,
    )
    if results:
        log.info(
            "Top-5 community scores: %s",
            [r["risk_score"] for r in results[:5]],
        )

    return results




if __name__ == "__main__":
    run_baseline()
