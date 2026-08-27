"""
ARGUS FastAPI Backend
=====================
Serves pipeline outputs as a REST API for the React frontend.

Run with:
    uvicorn api.main:app --port 8000

Security posture
----------------
CORS: configured via ALLOWED_ORIGINS env var (default: localhost:5173, 127.0.0.1:5173).
Rate limiting: configured via RATE_LIMIT_DEFAULT env var (default: 60/minute per IP).
Authentication: Not implemented. ARGUS is a read-only, defense-only system
      (it flags and scores; it cannot block funds or modify any data). For
      this prototype scope, CORS lockdown + rate limiting is an appropriate
      and correctly-scoped security posture. If deployed in a multi-tenant
      or public environment, add API key validation via a header check against
      a secrets store — do NOT use hardcoded keys.

Endpoints
---------
GET /health                Dedicated platform health check
GET /                      Service metadata & status
GET /clusters              Ranked cluster list (query: threshold, min_size, max_size, limit)
GET /clusters/{id}         Single cluster with full evidence
GET /clusters/{id}/graph   Cytoscape.js elements (nodes + edges)
GET /metrics               Precision/recall at all configured thresholds
GET /fp-cost               False-positive cost table
GET /dataset-stats         Summary statistics about the generated dataset
GET /config                Display-safe system constants and hyperparameters for UI sync
"""

import json
import logging
import sys
from pathlib import Path
from functools import lru_cache

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from contextlib import asynccontextmanager

# Allow import of config from project root
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("argus.api")

# Lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Ensure baseline pipeline outputs exist on server startup.
    If missing and AUTO_RUN_PIPELINE_ON_STARTUP is enabled,
    generates dataset, builds graph, and runs detection automatically.
    """
    outputs_present = (
        cfg.BASELINE_RESULTS_JSON.exists()
        and cfg.METRICS_REPORT_JSON.exists()
        and cfg.FP_COST_TABLE_CSV.exists()
        and cfg.ACCOUNTS_CSV.exists()
    )
    if outputs_present:
        logger.info("Found existing pipeline outputs in %s. Ready to serve.", cfg.OUTPUTS_DIR)
    elif cfg.AUTO_RUN_PIPELINE_ON_STARTUP:
        logger.info(
            "Pipeline outputs missing in %s. Running automated startup pipeline generation...",
            cfg.OUTPUTS_DIR,
        )
        try:
            from run_pipeline import main as run_pipeline_main
            run_pipeline_main(["--skip-gnn"])
            logger.info("Pipeline startup generation completed successfully.")
        except Exception as e:
            logger.error("Failed to generate pipeline outputs on startup: %s", e, exc_info=True)
    else:
        logger.warning(
            "Pipeline outputs missing in %s and AUTO_RUN_PIPELINE_ON_STARTUP is disabled.",
            cfg.OUTPUTS_DIR,
        )
    yield


limiter = Limiter(key_func=get_remote_address, default_limits=[cfg.RATE_LIMIT_DEFAULT])

app = FastAPI(
    title="ARGUS API",
    description="Collusion detection pipeline results for the ARGUS analyst workstation.",
    version="1.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS origin configuration
logger.info("Configured CORS allowed origins: %s", cfg.ALLOWED_ORIGINS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cfg.ALLOWED_ORIGINS,
    allow_credentials=True if cfg.ALLOWED_ORIGINS != ["*"] else False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Data loaders (mtime-aware cached loaders for ultra-low latency under concurrency)

@lru_cache(maxsize=1)
def _load_clusters_from_path(path_str: str, mtime: float) -> list[dict]:
    with open(path_str) as f:
        return json.load(f)


def _load_clusters() -> list[dict]:
    path = cfg.BASELINE_RESULTS_JSON
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Baseline cluster results not found at '{path}'. Run 'python run_pipeline.py' first.",
        )
    return _load_clusters_from_path(str(path), path.stat().st_mtime)


@lru_cache(maxsize=1)
def _load_metrics_from_path(path_str: str, mtime: float) -> dict:
    with open(path_str) as f:
        return json.load(f)


def _load_metrics() -> dict:
    path = cfg.METRICS_REPORT_JSON
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Metrics report not found at '{path}'. Run 'python run_pipeline.py' first.",
        )
    return _load_metrics_from_path(str(path), path.stat().st_mtime)


def _load_fp_cost() -> list[dict]:
    import csv
    path = cfg.FP_COST_TABLE_CSV
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"FP cost table not found at '{path}'. Run 'python run_pipeline.py' first.",
        )
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def _cluster_index_cached(path_str: str, mtime: float) -> dict[int, dict]:
    clusters = _load_clusters_from_path(path_str, mtime)
    return {c["community_id"]: c for c in clusters}


def _cluster_index() -> dict[int, dict]:
    path = cfg.BASELINE_RESULTS_JSON
    if not path.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Baseline cluster results not found at '{path}'. Run 'python run_pipeline.py' first.",
        )
    return _cluster_index_cached(str(path), path.stat().st_mtime)


# Graph element and summary builders

def _risk_tier(score: float) -> str:
    if score >= cfg.VIZ_HIGH_RISK_THRESHOLD:
        return "high"
    if score >= cfg.VIZ_MEDIUM_RISK_THRESHOLD:
        return "medium"
    return "low"


def _cluster_summary(c: dict) -> dict:
    """Return a lean summary dict for the ranked list."""
    ev = c.get("evidence", [])
    top_types: list[str] = []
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
    Convert cluster members and evidence into Cytoscape.js element format.

    Node types:  account (teal circle), identifier (saffron square hub)
    Edge types:  account_link (dotted connector from each account to shared hub)
    """
    elements: list[dict] = []
    seen_hubs: set[str] = set()

    for acc_id in cluster["members"]:
        elements.append({
            "data": {"id": f"acc_{acc_id}", "label": f"#{acc_id}", "type": "account"},
            "classes": "account-node",
        })

    for ev in cluster.get("evidence", []):
        a = ev["account_a"]
        b = ev["account_b"]
        weight = ev.get("combined_weight", 1.0)

        for ident_type in ev.get("shared_identifiers", []):
            hub_id = f"hub_{a}_{b}_{ident_type}"
            if hub_id not in seen_hubs:
                seen_hubs.add(hub_id)
                elements.append({
                    "data": {
                        "id": hub_id,
                        "label": ident_type.replace("shared_", "").upper(),
                        "type": "identifier",
                        "ident_type": ident_type,
                    },
                    "classes": "identifier-node",
                })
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


# Endpoints

@app.get("/clusters")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_clusters(
    request: Request,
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
        if c["risk_score"] >= threshold and min_size <= c["size"] <= max_size
    ]
    return {"total": len(filtered), "threshold": threshold, "clusters": filtered[:limit]}


@lru_cache(maxsize=1)
def _load_accounts_map_cached(path_str: str, mtime: float) -> dict[int, dict]:
    import pandas as pd
    df = pd.read_csv(path_str)
    df = df.where(pd.notnull(df), None)
    records = df.to_dict(orient="records")
    return {int(r["account_id"]): r for r in records}


def _accounts_map() -> dict[int, dict]:
    path = cfg.ACCOUNTS_CSV
    if not path.exists():
        return {}
    return _load_accounts_map_cached(str(path), path.stat().st_mtime)


def _enrich_cluster(cluster: dict) -> dict:
    """Enrich cluster with member profiles and rich evidence details."""
    acc_map = _accounts_map()
    members = cluster.get("members", [])
    
    # 1. Member details map
    member_details = {}
    for m in members:
        acc = acc_map.get(int(m))
        if acc:
            member_details[m] = {
                "account_id": int(acc["account_id"]),
                "account_age_days": int(acc.get("account_age_days", 0)),
                "transaction_velocity": round(float(acc.get("transaction_velocity", 0)), 3),
                "avg_order_value": round(float(acc.get("avg_order_value", 0)), 2),
                "refund_rate": round(float(acc.get("refund_rate", 0)), 4),
                "promo_usage_rate": round(float(acc.get("promo_usage_rate", 0)), 4),
                "device_id": acc.get("device_id"),
                "ip_id": acc.get("ip_id"),
                "address_id": acc.get("address_id"),
                "payment_id": acc.get("payment_id"),
                "is_fraud_ring": bool(acc.get("is_fraud_ring", False)),
                "ring_id": acc.get("ring_id"),
            }
        else:
            member_details[m] = {
                "account_id": int(m),
                "account_age_days": 0,
                "transaction_velocity": 0,
                "avg_order_value": 0,
                "refund_rate": 0,
                "promo_usage_rate": 0,
            }

    # 2. Enriched evidence list
    enriched_evidence = []
    for ev in cluster.get("evidence", []):
        a_id = ev["account_a"]
        b_id = ev["account_b"]
        acc_a = member_details.get(a_id, {})
        acc_b = member_details.get(b_id, {})
        
        shared_idents = ev.get("shared_identifiers", [])
        ident_details = []
        for ident in shared_idents:
            if ident == "shared_device":
                val = acc_a.get("device_id")
                ident_details.append({
                    "type": "shared_device",
                    "label": "DEVICE FINGERPRINT",
                    "category": "device",
                    "raw_value": val,
                    "display_value": f"DEV-FPR-{int(val):06d}" if val is not None else "DEV-UNKNOWN",
                    "confidence": "High (Deterministic hardware collision)",
                    "weight": cfg.EDGE_WEIGHTS.get("shared_device", 1.5),
                })
            elif ident == "shared_payment":
                val = acc_a.get("payment_id")
                ident_details.append({
                    "type": "shared_payment",
                    "label": "PAYMENT INSTRUMENT",
                    "category": "payment",
                    "raw_value": val,
                    "display_value": f"PMT-INST-{int(val):06d}" if val is not None else "PMT-UNKNOWN",
                    "confidence": "High (Shared financial instrument token)",
                    "weight": cfg.EDGE_WEIGHTS.get("shared_payment", 1.5),
                })
            elif ident == "shared_ip":
                val = acc_a.get("ip_id")
                ident_details.append({
                    "type": "shared_ip",
                    "label": "IP SUBNET / NETWORK",
                    "category": "ip",
                    "raw_value": val,
                    "display_value": f"IP-NET-{int(val):06d}" if val is not None else "IP-UNKNOWN",
                    "confidence": "Medium (Co-located network subnet)",
                    "weight": cfg.EDGE_WEIGHTS.get("shared_ip", 0.6),
                })
            elif ident == "shared_address":
                val = acc_a.get("address_id")
                ident_details.append({
                    "type": "shared_address",
                    "label": "SHIPPING / BILLING ADDRESS",
                    "category": "address",
                    "raw_value": val,
                    "display_value": f"ADDR-LOC-{int(val):06d}" if val is not None else "ADDR-UNKNOWN",
                    "confidence": "Medium (Identical delivery destination)",
                    "weight": cfg.EDGE_WEIGHTS.get("shared_address", 0.4),
                })

        risk_flags = []
        if acc_a.get("account_age_days", 999) < 90 and acc_b.get("account_age_days", 999) < 90:
            risk_flags.append(f"Synchronized Account Genesis (A: {acc_a.get('account_age_days')}d, B: {acc_b.get('account_age_days')}d)")
        if acc_a.get("refund_rate", 0) > 0.20 or acc_b.get("refund_rate", 0) > 0.20:
            avg_ref = ((acc_a.get('refund_rate', 0) + acc_b.get('refund_rate', 0)) / 2 * 100)
            risk_flags.append(f"Elevated Refund Velocity (Avg: {avg_ref:.1f}%)")
        if acc_a.get("promo_usage_rate", 0) > 0.40 or acc_b.get("promo_usage_rate", 0) > 0.40:
            avg_prm = ((acc_a.get('promo_usage_rate', 0) + acc_b.get('promo_usage_rate', 0)) / 2 * 100)
            risk_flags.append(f"Promo Exploitation Pattern (Avg: {avg_prm:.1f}%)")
        if len(shared_idents) >= 2:
            risk_flags.append(f"Multi-Channel Collision ({len(shared_idents)} distinct identifier types)")
        if ev.get("combined_weight", 0) >= 10.0:
            risk_flags.append(f"Extreme Evidentiary Link Weight ({ev.get('combined_weight', 0):.1f})")

        enriched_evidence.append({
            **ev,
            "identifier_details": ident_details,
            "account_a_profile": acc_a,
            "account_b_profile": acc_b,
            "risk_flags": risk_flags,
        })

    return {
        **cluster,
        "risk_tier": _risk_tier(cluster["risk_score"]),
        "member_details": member_details,
        "evidence": enriched_evidence,
    }


@app.get("/clusters/{community_id}")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_cluster_detail(request: Request, community_id: int):
    """Return full cluster detail including evidence and features."""
    idx = _cluster_index()
    cluster = idx.get(community_id)
    if cluster is None:
        raise HTTPException(status_code=404, detail=f"Cluster {community_id} not found.")
    return _enrich_cluster(cluster)


@app.get("/clusters/{community_id}/graph")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_cluster_graph(request: Request, community_id: int):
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
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_metrics(request: Request):
    """Return ring-level precision/recall at all configured thresholds."""
    return _load_metrics()


@app.get("/fp-cost")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_fp_cost(request: Request):
    """Return false-positive cost table across thresholds."""
    fp = _load_fp_cost()
    return [
        {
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
        }
        for row in fp
    ]


@app.get("/dataset-stats")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_dataset_stats(request: Request):
    """Return summary statistics about the generated dataset."""
    import pandas as pd

    if not cfg.ACCOUNTS_CSV.exists():
        raise HTTPException(
            status_code=503,
            detail=f"Dataset file '{cfg.ACCOUNTS_CSV}' not found. Run pipeline first.",
        )

    acc = pd.read_csv(cfg.ACCOUNTS_CSV)
    stats: dict = {
        "total_accounts": len(acc),
        "fraud_ring_accounts": int(acc["is_fraud_ring"].sum()),
        "fraud_ring_pct": round(acc["is_fraud_ring"].mean() * 100, 2),
    }

    if cfg.RING_LABELS_CSV.exists():
        labels = pd.read_csv(cfg.RING_LABELS_CSV)
        stats["total_rings"] = int(labels["ring_id"].nunique())

    stats["total_transactions"] = (
        sum(1 for _ in open(cfg.TRANSACTIONS_CSV)) - 1
        if cfg.TRANSACTIONS_CSV.exists()
        else 0
    )
    stats["total_edges"] = (
        sum(1 for _ in open(cfg.EDGES_RAW_CSV)) - 1
        if cfg.EDGES_RAW_CSV.exists()
        else 0
    )

    clusters = _load_clusters()
    stats["total_communities"] = len(clusters)
    stats["dataset_label"] = "Synthetic (injected fraud rings)"
    return stats


@app.get("/config")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def get_config(request: Request):
    """Return system configuration parameters for UI synchronization."""
    return {
        "iou_match_threshold": cfg.IOU_MATCH_THRESHOLD,
        "eval_thresholds": cfg.EVAL_THRESHOLDS,
        "fp_cost_per_account_usd": cfg.FP_COST_PER_ACCOUNT_USD,
        "edge_weights": cfg.EDGE_WEIGHTS,
        "louvain_resolution": cfg.LOUVAIN_RESOLUTION,
        "scorer_weights": cfg.SCORER_WEIGHTS,
        "min_cluster_size": cfg.MIN_CLUSTER_SIZE,
        "viz_high_risk_threshold": cfg.VIZ_HIGH_RISK_THRESHOLD,
        "viz_medium_risk_threshold": cfg.VIZ_MEDIUM_RISK_THRESHOLD,
    }


@app.get("/health")
def health_check(request: Request):
    """Dedicated health-check endpoint for load balancers and deployment platforms."""
    pipeline_ready = (
        cfg.BASELINE_RESULTS_JSON.exists()
        and cfg.METRICS_REPORT_JSON.exists()
        and cfg.FP_COST_TABLE_CSV.exists()
        and cfg.ACCOUNTS_CSV.exists()
    )
    return {
        "status": "healthy" if pipeline_ready else "degraded",
        "service": "ARGUS API",
        "version": "1.0.0",
        "pipeline_ready": pipeline_ready,
    }


@app.get("/")
@limiter.limit(cfg.RATE_LIMIT_DEFAULT)
def root(request: Request):
    return {"service": "ARGUS API", "version": "1.0.0", "docs": "/docs", "health": "/health"}
