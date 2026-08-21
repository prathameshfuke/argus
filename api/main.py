"""
ARGUS FastAPI Backend
=====================
Serves pipeline outputs as a REST API for the React frontend.

Run with:
    uvicorn api.main:app --reload --port 8000

Endpoints
---------
GET /clusters              Ranked cluster list (query: threshold, min_size, max_size, limit)
GET /clusters/{id}         Single cluster with full evidence
GET /clusters/{id}/graph   Cytoscape.js elements (nodes + edges)
GET /metrics               Precision/recall at all configured thresholds
GET /fp-cost               False-positive cost table
GET /dataset-stats         Summary statistics about the generated dataset
"""

import json
import sys
from pathlib import Path
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

# Allow import of config from project root
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

# ---- App ------------------------------------------------------------------ #

app = FastAPI(
    title="ARGUS API",
    description="Collusion detection pipeline results for the ARGUS analyst workstation.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # tighten to localhost:5173 in production
    allow_methods=["GET"],
    allow_headers=["*"],
)

# ---- Data loaders (cached after first read) ------------------------------- #

def _load_clusters() -> list[dict]:
    path = cfg.BASELINE_RESULTS_JSON
    if not path.exists():
        raise HTTPException(
            status_code=503, 
            detail=f"Baseline cluster results not found at '{path}'. Run 'python run_pipeline.py' first."
        )
    with open(path) as f:
        return json.load(f)


def _load_metrics() -> dict:
    path = cfg.METRICS_REPORT_JSON
    if not path.exists():
        raise HTTPException(
            status_code=503, 
            detail=f"Metrics report not found at '{path}'. Run 'python run_pipeline.py' first."
        )
    with open(path) as f:
        return json.load(f)


def _load_fp_cost() -> list[dict]:
    import csv
    path = cfg.FP_COST_TABLE_CSV
    if not path.exists():
        raise HTTPException(
            status_code=503, 
            detail=f"FP cost table not found at '{path}'. Run 'python run_pipeline.py' first."
        )
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _cluster_index() -> dict[int, dict]:
    return {c["community_id"]: c for c in _load_clusters()}


# ---- Helper --------------------------------------------------------------- #

def _risk_tier(score: float) -> str:
    if score >= cfg.VIZ_HIGH_RISK_THRESHOLD:
        return "high"
    if score >= cfg.VIZ_MEDIUM_RISK_THRESHOLD:
        return "medium"
    return "low"


def _cluster_summary(c: dict) -> dict:
    """Return a lean summary dict for the ranked list."""
    ev = c.get("evidence", [])
    top_types = []
    if ev:
        for e in ev[:3]:
            for t in e.get("shared_identifiers", []):
                if t not in top_types:
                    top_types.append(t)
    return {
        "community_id": c["community_id"],
        "size": c["size"],
        "risk_score": c["risk_score"],
        "risk_tier": _risk_tier(c["risk_score"]),
        "top_edge_types": top_types[:3],
        "density": c["features"].get("density", 0),
        "avg_refund_rate": c["features"].get("avg_refund_rate", 0),
        "avg_promo_usage_rate": c["features"].get("avg_promo_usage_rate", 0),
        "young_account_fraction": c["features"].get("young_account_fraction", 0),
    }


def _build_cytoscape_elements(cluster: dict) -> list[dict]:
    """
    Convert a cluster's members and evidence into Cytoscape.js element format.

    Node types
    ----------
    account  — circular teal node (one per member account)
    identifier — square saffron node (one per shared identifier link)

    Edge types
    ----------
    account_to_identifier  — dotted neutral connector
    identifier_shared      — vermilion solid edge between two accounts via identifier
    """
    elements: list[dict] = []
    seen_identifiers: set[str] = set()

    # Account nodes
    for acc_id in cluster["members"]:
        elements.append({
            "data": {"id": f"acc_{acc_id}", "label": f"#{acc_id}", "type": "account"},
            "classes": "account-node",
        })

    # Evidence edges → create identifier hub nodes
    for ev in cluster.get("evidence", []):
        a = ev["account_a"]
        b = ev["account_b"]
        shared = ev.get("shared_identifiers", [])
        weight = ev.get("combined_weight", 1.0)

        for ident_type in shared:
            hub_id = f"hub_{a}_{b}_{ident_type}"
            if hub_id not in seen_identifiers:
                seen_identifiers.add(hub_id)
                elements.append({
                    "data": {
                        "id": hub_id,
                        "label": ident_type.replace("shared_", "").upper(),
                        "type": "identifier",
                        "ident_type": ident_type,
                    },
                    "classes": "identifier-node",
                })
                # Edges from both accounts to this hub
                elements.append({
                    "data": {
                        "id": f"e_{a}_{hub_id}",
                        "source": f"acc_{a}",
                        "target": hub_id,
                        "weight": weight,
                        "edge_type": "account_link",
                    },
                    "classes": "account-link",
                })
                elements.append({
                    "data": {
                        "id": f"e_{b}_{hub_id}",
                        "source": f"acc_{b}",
                        "target": hub_id,
                        "weight": weight,
                        "edge_type": "account_link",
                    },
                    "classes": "account-link",
                })

    return elements


# ---- Routes --------------------------------------------------------------- #

@app.get("/clusters")
def get_clusters(
    threshold: float = Query(0.5, ge=0.0, le=1.0, description="Minimum risk score"),
    min_size: int = Query(3, ge=1, description="Minimum cluster size"),
    max_size: int = Query(500, ge=1, description="Maximum cluster size"),
    limit: int = Query(100, ge=1, le=500, description="Maximum number of results"),
):
    """Return ranked cluster summaries filtered by threshold and size."""
    clusters = _load_clusters()
    filtered = [
        _cluster_summary(c)
        for c in clusters
        if c["risk_score"] >= threshold
        and min_size <= c["size"] <= max_size
    ]
    return {
        "total": len(filtered),
        "threshold": threshold,
        "clusters": filtered[:limit],
    }


@app.get("/clusters/{community_id}")
def get_cluster_detail(community_id: int):
    """Return full cluster detail including evidence and features."""
    idx = _cluster_index()
    cluster = idx.get(community_id)
    if cluster is None:
        raise HTTPException(status_code=404, detail=f"Cluster {community_id} not found.")
    return {
        **cluster,
        "risk_tier": _risk_tier(cluster["risk_score"]),
    }


@app.get("/clusters/{community_id}/graph")
def get_cluster_graph(community_id: int):
    """Return Cytoscape.js elements for the cluster graph specimen."""
    idx = _cluster_index()
    cluster = idx.get(community_id)
    if cluster is None:
        raise HTTPException(status_code=404, detail=f"Cluster {community_id} not found.")
    elements = _build_cytoscape_elements(cluster)
    return {
        "community_id": community_id,
        "elements": elements,
        "node_count": len(cluster["members"]),
        "edge_count": len(cluster.get("evidence", [])),
    }


@app.get("/metrics")
def get_metrics():
    """Return ring-level precision/recall at all configured thresholds."""
    return _load_metrics()


@app.get("/fp-cost")
def get_fp_cost():
    """Return false-positive cost table across thresholds."""
    fp = _load_fp_cost()
    result = []
    for row in fp:
        result.append({
            "threshold": float(row["threshold"]),
            "flagged_clusters": int(row["flagged_clusters"]),
            "precision": float(row["precision"]),
            "recall": float(row["recall"]),
            "f1": float(row["f1"]),
            "true_positives": int(row["true_positives"]),
            "false_positives": int(row["false_positives"]),
            "false_negatives": int(row["false_negatives"]),
            "legitimate_accounts_flagged": int(row["legitimate_accounts_flagged"]),
            "estimated_fp_cost_usd": float(row["estimated_fp_cost_usd"]),
        })
    return result


@app.get("/dataset-stats")
def get_dataset_stats():
    """Return summary statistics about the generated dataset."""
    import pandas as pd
    stats: dict = {}
    if not cfg.ACCOUNTS_CSV.exists():
        raise HTTPException(status_code=503, detail=f"Dataset file '{cfg.ACCOUNTS_CSV}' not found. Run pipeline first.")
    
    acc = pd.read_csv(cfg.ACCOUNTS_CSV)
    stats["total_accounts"] = len(acc)
    stats["fraud_ring_accounts"] = int(acc["is_fraud_ring"].sum())
    stats["fraud_ring_pct"] = round(acc["is_fraud_ring"].mean() * 100, 2)

    if cfg.RING_LABELS_CSV.exists():
        labels = pd.read_csv(cfg.RING_LABELS_CSV)
        stats["total_rings"] = int(labels["ring_id"].nunique())
    
    if cfg.TRANSACTIONS_CSV.exists():
        with open(cfg.TRANSACTIONS_CSV) as f:
            stats["total_transactions"] = sum(1 for _ in f) - 1
    else:
        stats["total_transactions"] = 0

    if cfg.EDGES_RAW_CSV.exists():
        with open(cfg.EDGES_RAW_CSV) as f:
            stats["total_edges"] = sum(1 for _ in f) - 1
    else:
        stats["total_edges"] = 0

    clusters = _load_clusters()
    stats["total_communities"] = len(clusters)
    stats["dataset_label"] = "Synthetic (injected fraud rings)"
    return stats


@app.get("/")
def root():
    return {"service": "ARGUS API", "version": "1.0.0", "docs": "/docs"}
