"""
ARGUS Graph Builder
====================
Reads the raw shared-identifier edge list and constructs a weighted,
multi-edge-type NetworkX graph suitable for Louvain community detection
and PyTorch Geometric ingestion.

Output
------
graph.gpickle  — a networkx.Graph where:
  - Nodes are account IDs with feature attributes
  - Edges carry 'edge_type' and 'weight' attributes
  - Graph-level metadata includes basic statistics
"""

import logging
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
    edge_type  (str)  — one of: shared_device, shared_ip, shared_address, shared_payment
    weight     (float) — from cfg.EDGE_WEIGHTS lookup

    When multiple identifier types link the same pair of accounts, the edge weight
    is **accumulated** (sum of per-type weights), making multi-identifier links
    stronger signals.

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

    # Add edges — accumulate weights for multi-identifier links
    log.info("Adding %d raw edge records ...", len(edges))
    for _, row in edges.iterrows():
        a = int(row["account_a"])
        b = int(row["account_b"])
        etype = str(row["edge_type"])
        weight_increment = cfg.EDGE_WEIGHTS.get(etype, 0.5)

        if G.has_edge(a, b):
            # Accumulate weight; track all edge types on this pair
            G[a][b]["weight"] += weight_increment
            existing_types = G[a][b]["edge_types"]
            if etype not in existing_types:
                existing_types.append(etype)
        else:
            G.add_edge(a, b, weight=weight_increment, edge_types=[etype])

    # Attach summary stats as graph-level metadata
    G.graph["num_nodes"] = G.number_of_nodes()
    G.graph["num_edges"] = G.number_of_edges()
    G.graph["density"] = nx.density(G)
    G.graph["num_connected_components"] = nx.number_connected_components(G)

    log.info(
        "Graph built: %d nodes, %d edges, density=%.6f, components=%d",
        G.graph["num_nodes"],
        G.graph["num_edges"],
        G.graph["density"],
        G.graph["num_connected_components"],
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
