"""
ARGUS Graph Builder
====================
Reads the raw shared-identifier edge list and constructs a weighted,
multi-edge-type NetworkX graph suitable for Louvain community detection
and PyTorch Geometric ingestion.

Edge Weighting Strategy
-----------------------
Two modes are available (controlled by cfg.USE_IDF_EDGE_WEIGHTS):

1. Type-weight only (legacy): each edge gets a fixed weight from cfg.EDGE_WEIGHTS
   based on identifier type (device=1.0, payment=0.9, ip=0.7, address=0.5).

2. IDF-weighted (default): the type weight is multiplied by an inverse-frequency
   factor: idf = log(N / count + 1), where N = total number of accounts and
   count = number of accounts sharing this specific identifier value.
   This makes rare shared identifiers (shared by only 2–3 accounts) much
   stronger signals than popular ones (shared by 50+ accounts, e.g. a
   corporate IP or household address).

Output
------
graph.gpickle  — a networkx.Graph where:
  - Nodes are account IDs with feature attributes
  - Edges carry 'edge_types' (list) and 'weight' (float) attributes
  - Graph-level metadata includes basic statistics
"""

import logging
import math
import pickle
import sys
from pathlib import Path

import networkx as nx
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# IDF Weight Computation
# ---------------------------------------------------------------------------

def _compute_idf_multipliers(edges: pd.DataFrame, num_accounts: int) -> dict[tuple[str, int], float]:
    """
    Compute an IDF multiplier for each (edge_type, identifier_value) pair.

    Formula: idf = log((num_accounts + 1) / (count + 1))
    where count = number of accounts sharing this specific identifier value.

    A shared device used by exactly 2 accounts gives idf ≈ log(25001) ≈ 10.1.
    A shared IP used by 200 accounts gives idf ≈ log(251) ≈ 5.5.
    Rare identifiers are weighted more strongly.

    Returns dict mapping (edge_type, identifier_value) → idf float.
    """
    # Count distinct accounts per (edge_type, identifier_value)
    # edges has columns: account_a, account_b, edge_type, identifier_value
    # Each row represents one pair sharing one identifier, so count of distinct
    # accounts = number of pairs + 1 (for the chain), approximated here by
    # groupby size * 2 / avg_pair_size. Simpler: count rows per group as proxy.
    counts = (
        edges.groupby(["edge_type", "identifier_value"])
        .size()
        .reset_index(name="pair_count")
    )
    # Approximate accounts sharing = pair_count + 1 (for small groups, exact for size-2)
    multipliers: dict[tuple[str, int], float] = {}
    for _, row in counts.iterrows():
        approx_accounts = int(row["pair_count"]) + 1
        idf = math.log((num_accounts + 1) / (approx_accounts + 1))
        multipliers[(str(row["edge_type"]), int(row["identifier_value"]))] = max(idf, 0.0)
    return multipliers


# ---------------------------------------------------------------------------
# Graph Construction
# ---------------------------------------------------------------------------

def build_graph(
    accounts_csv: Path = cfg.ACCOUNTS_CSV,
    edges_csv: Path = cfg.EDGES_RAW_CSV,
    output_path: Path = cfg.GRAPH_PICKLE,
) -> nx.Graph:
    """
    Construct a weighted NetworkX graph from accounts and shared-identifier edges.

    Node attributes
    ---------------
    account_age_days, transaction_velocity, avg_order_value,
    refund_rate, promo_usage_rate, is_fraud_ring, ring_id

    Edge attributes
    ---------------
    edge_types  (list[str]) — all identifier types linking this pair
    weight      (float)     — accumulated weight; IDF-scaled if cfg.USE_IDF_EDGE_WEIGHTS

    Parameters
    ----------
    accounts_csv  : path to accounts.csv
    edges_csv     : path to edges_raw.csv
    output_path   : where to save the resulting graph pickle

    Returns
    -------
    G : networkx.Graph
    """
    log.info("Loading accounts from %s ...", accounts_csv)
    accounts = pd.read_csv(accounts_csv)

    log.info("Loading edges from %s ...", edges_csv)
    edges = pd.read_csv(edges_csv)

    # Precompute IDF multipliers if enabled
    use_idf = getattr(cfg, "USE_IDF_EDGE_WEIGHTS", True)
    idf_multipliers: dict[tuple[str, int], float] = {}
    if use_idf:
        log.info("Computing IDF edge weight multipliers ...")
        idf_multipliers = _compute_idf_multipliers(edges, num_accounts=len(accounts))
        log.info("IDF multipliers computed for %d (type, identifier) pairs.", len(idf_multipliers))

    # --- Build graph ---
    G = nx.Graph()
    G.name = "ARGUS Shared-Identifier Graph"

    # Add nodes with feature attributes
    log.info("Adding %d nodes ...", len(accounts))
    for _, row in accounts.iterrows():
        G.add_node(
            int(row["account_id"]),
            account_age_days=int(row["account_age_days"]),
            transaction_velocity=float(row["transaction_velocity"]),
            avg_order_value=float(row["avg_order_value"]),
            refund_rate=float(row["refund_rate"]),
            promo_usage_rate=float(row["promo_usage_rate"]),
            is_fraud_ring=bool(row["is_fraud_ring"]),
            ring_id=None if pd.isna(row["ring_id"]) else int(row["ring_id"]),
        )

    # Add edges — accumulate weights for multi-identifier links with evidentiary filtering and boosting
    filter_single_weak = getattr(cfg, "FILTER_SINGLE_WEAK_EDGES", False)
    multi_boost = getattr(cfg, "MULTI_IDENTIFIER_BOOST", 1.0)
    log.info(
        "Adding %d raw edge records (IDF weighting=%s, filter_single_weak=%s, multi_boost=%.2f) ...",
        len(edges),
        use_idf,
        filter_single_weak,
        multi_boost,
    )

    pair_edges: dict[tuple[int, int], list[tuple[str, int]]] = {}
    for _, row in edges.iterrows():
        a = int(row["account_a"])
        b = int(row["account_b"])
        if a > b:
            a, b = b, a
        pair_edges.setdefault((a, b), []).append((str(row["edge_type"]), int(row["identifier_value"])))

    for (a, b), etype_list in pair_edges.items():
        distinct_types = list(set(e[0] for e in etype_list))

        # Evidentiary gating: prune singleton links supported solely by a single weak identifier (IP or address alone)
        if filter_single_weak and len(distinct_types) == 1 and distinct_types[0] in ("shared_address", "shared_ip"):
            continue

        total_weight = 0.0
        for etype, val in etype_list:
            base_weight = cfg.EDGE_WEIGHTS.get(etype, 0.5)
            if use_idf:
                idf = idf_multipliers.get((etype, val), 1.0)
                total_weight += base_weight * idf
            else:
                total_weight += base_weight

        # Multi-identifier confirmation boost
        if multi_boost > 1.0 and len(distinct_types) >= 2:
            total_weight *= (multi_boost ** (len(distinct_types) - 1))

        G.add_edge(a, b, weight=total_weight, edge_types=distinct_types)

    # Attach summary stats as graph-level metadata
    G.graph["num_nodes"] = G.number_of_nodes()
    G.graph["num_edges"] = G.number_of_edges()
    G.graph["density"] = nx.density(G)
    G.graph["num_connected_components"] = nx.number_connected_components(G)
    G.graph["idf_weighting"] = use_idf

    log.info(
        "Graph built: %d nodes, %d edges, density=%.6f, components=%d, IDF=%s",
        G.graph["num_nodes"],
        G.graph["num_edges"],
        G.graph["density"],
        G.graph["num_connected_components"],
        use_idf,
    )

    # --- Save ---
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        pickle.dump(G, f)
    log.info("Graph saved to %s", output_path)

    return G


def load_graph(path: Path = cfg.GRAPH_PICKLE) -> nx.Graph:
    """Load and return a previously-built graph pickle."""
    with open(path, "rb") as f:
        return pickle.load(f)


# ---------------------------------------------------------------------------
# Subgraph Utilities
# ---------------------------------------------------------------------------

def extract_cluster_subgraph(G: nx.Graph, node_ids: list[int]) -> nx.Graph:
    """
    Return the induced subgraph on *node_ids*, with all original attributes.

    Useful for per-cluster visualization and feature extraction.
    """
    return G.subgraph(node_ids).copy()


def graph_summary(G: nx.Graph) -> dict:
    """Return a dict of key graph statistics for logging/display."""
    degrees = [d for _, d in G.degree()]
    return {
        "num_nodes": G.number_of_nodes(),
        "num_edges": G.number_of_edges(),
        "density": nx.density(G),
        "avg_degree": sum(degrees) / len(degrees) if degrees else 0.0,
        "max_degree": max(degrees) if degrees else 0,
        "num_connected_components": nx.number_connected_components(G),
        "num_isolated_nodes": sum(1 for d in degrees if d == 0),
    }


if __name__ == "__main__":
    build_graph()
