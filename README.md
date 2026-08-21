# ARGUS — Abuse-Ring Graph-based User Sentinel

**Track:** AI Risk Manager — Razorpay AI Builder Internship 2026

ARGUS is a graph-based collusion detection system for merchant fraud prevention. It identifies clusters of merchant accounts operating as coordinated abuse rings by building a shared-identifier graph (device fingerprint, IP address, shipping/billing address, payment instrument), running Louvain community detection, scoring each cluster with a six-feature weighted risk model, and surfacing ranked, explainable evidence dossiers for human analyst review. Individual-transaction fraud models cannot see these signals because the evidence lives in the *relationships* between accounts — ARGUS is built specifically to exploit that structure.

ARGUS is a **detection and evidence system only**. It does not freeze funds, block transactions, or take automated enforcement action. Every flagged cluster requires explicit human review.

---

## Architecture

```mermaid
graph TD
    subgraph Pipeline ["Pipeline (run_pipeline.py)"]
        GEN["data/generator.py<br/>Synthetic accounts + fraud ring injection<br/>accounts.csv · transactions.csv · edges_raw.csv · ring_labels.csv"]
        GB["data/graph_builder.py<br/>Shared-identifier NetworkX graph<br/>graph.gpickle"]
        BL["detection/baseline.py<br/>Louvain community detection + risk scorer<br/>baseline_results.json"]
        EV["evaluation/metrics.py<br/>IoU ring matching · FP cost table<br/>metrics_report.json · fp_cost_table.csv"]
        GNN["detection/gnn_model.py<br/>GraphSAGE stretch goal (--skip-gnn)<br/>gnn_results.json"]
        VIZ["visualization/plot.py<br/>Pyvis HTML cluster graphs<br/>outputs/clusters/*.html"]

        GEN --> GB
        GB --> BL
        GB --> GNN
        BL --> EV
        BL --> VIZ
        GNN --> EV
    end

    subgraph Backend ["FastAPI Backend (api/main.py)"]
        API["REST Endpoints<br/>/clusters · /clusters/id · /clusters/id/graph<br/>/metrics · /fp-cost · /dataset-stats"]
    end

    subgraph Frontend ["React Frontend (frontend/src/)"]
        APP["App.jsx<br/>State · API fetch · error routing"]
        RAIL["CaseRail.jsx<br/>Collapsible navigation rail"]
        ML["MetricsLedger.jsx<br/>4 live metric cards"]
        RC["RankedCommunities.jsx<br/>Triage list"]
        EW["EvidenceWorkspace.jsx<br/>Dossier · score drivers · member grid"]
        CG["ClusterGraph.jsx<br/>Cytoscape.js network specimen"]
        MV["MetricsView.jsx<br/>FP cost table + takeaways"]
        METH["MethodologyView.jsx<br/>Scoring formula reference"]
    end

    EV --> API
    BL --> API
    API --> APP
    APP --> RAIL
    APP --> ML
    APP --> RC
    APP --> EW
    EW --> CG
    APP --> MV
    APP --> METH
```

---

## Data Flow

```mermaid
sequenceDiagram
    actor Analyst
    participant React as React Frontend<br/>(localhost:5173)
    participant API as FastAPI Backend<br/>(localhost:8000)
    participant FS as outputs/ filesystem

    Analyst->>React: Load dashboard (cold page load)
    React->>API: GET /fp-cost
    React->>API: GET /dataset-stats

    alt Pipeline outputs exist
        API->>FS: Read fp_cost_table.csv
        API->>FS: Read accounts.csv, ring_labels.csv
        FS-->>API: CSV rows
        API-->>React: FP cost table + dataset stats
    else Pipeline not yet run
        API-->>React: 503 "fp_cost_table.csv not found. Run run_pipeline.py first."
        React->>Analyst: Error banner: [API ERROR] FP Cost API Error: ...
    end

    Analyst->>React: Adjust threshold slider → 0.50
    React->>API: GET /clusters?threshold=0.5&limit=100
    API->>FS: Read baseline_results.json
    FS-->>API: Community list
    API-->>React: { total, threshold, clusters: [...] }
    React->>Analyst: Ranked risk community list, MetricsLedger updated

    Analyst->>React: Click community row #3720
    React->>API: GET /clusters/3720
    React->>API: GET /clusters/3720/graph
    API->>FS: Read baseline_results.json (cached)
    API-->>React: Full cluster detail + Cytoscape.js elements
    React->>Analyst: Evidence dossier, topology graph, score breakdown, member grid
```

---

## Screenshots

### Collusion Triage Desk
![Collusion Triage Desk](images/triage_workstation.png)

The primary analyst workstation. Threshold slider, ranked triage list, and interactive Cytoscape.js topology specimen render from live FastAPI responses with no hardcoded values.

### Collapsible Rail Mode
![Collapsible Sidebar](images/collapsed_workstation.png)

The navigation rail collapses to a 60px icon strip, maximising canvas space for graph and dossier inspection.

### Evaluation & False-Positive Cost
![Evaluation & FP Cost](images/metrics_cost.png)

Precision, recall, F1 and financial manual-review cost estimates across three operating thresholds. All values are derived from the evaluation harness against ground-truth ring labels — not hardcoded.

### System Architecture & Methodology
![Methodology View](images/methodology.png)

Scoring formula decomposition and graph modularity reference rendered in the frontend from static methodology content.

---

## Setup & Installation

### Prerequisites
- Python 3.11 or 3.12
- Node.js 18+ and npm

### 1. Clone and create virtual environment
```bash
git clone <repo-url>
cd argus
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Install frontend dependencies
```bash
cd frontend
npm install
cd ..
```

### 4. Run the pipeline (generates all outputs from scratch)
```bash
python run_pipeline.py --skip-gnn
```

This runs five stages in sequence:

| Stage | Module | Output |
|---|---|---|
| data | `data/generator.py` | `outputs/accounts.csv`, `outputs/transactions.csv`, `outputs/edges_raw.csv`, `outputs/ring_labels.csv` |
| graph | `data/graph_builder.py` | `outputs/graph.gpickle` |
| baseline | `detection/baseline.py` | `outputs/baseline_results.json` |
| evaluate | `evaluation/metrics.py` | `outputs/metrics_report.json`, `outputs/fp_cost_table.csv` |
| visualize | `visualization/plot.py` | `outputs/clusters/*.html` |

Use `--force` to re-run all stages even if outputs already exist. Use `--stage <name>` to run a single stage.

### 5. Start the FastAPI backend
```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Interactive API docs available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

### 6. Start the React frontend
```bash
cd frontend
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173) in your browser.

---

## API Reference

All endpoints require the pipeline to have been run first (`python run_pipeline.py --skip-gnn`). If pipeline outputs are missing, endpoints return HTTP 503 with a specific message naming the missing file.

### `GET /clusters`

Returns ranked community summaries filtered by risk score threshold and size.

Query parameters:
- `threshold` (float, default `0.5`) — minimum risk score
- `min_size` (int, default `3`) — minimum accounts per cluster
- `max_size` (int, default `500`) — maximum accounts per cluster
- `limit` (int, default `100`) — maximum results to return

Example response:
```json
{
  "total": 12,
  "threshold": 0.5,
  "clusters": [
    {
      "community_id": 3720,
      "size": 9,
      "risk_score": 0.74,
      "risk_tier": "high",
      "top_edge_types": ["shared_device", "shared_ip", "shared_address"],
      "density": 1.0,
      "avg_refund_rate": 0.3412,
      "avg_promo_usage_rate": 0.5231,
      "young_account_fraction": 1.0
    }
  ]
}
```

### `GET /clusters/{community_id}`

Full cluster detail including member list, all features, and shared-identifier evidence trail (capped at top-20 links).

Example response:
```json
{
  "community_id": 3720,
  "members": [1688, 3781, 4423, 5278, 5539, 11799, 17700, 19902, 41880],
  "size": 9,
  "risk_score": 0.74,
  "risk_tier": "high",
  "features": {
    "density": 1.0,
    "avg_refund_rate": 0.3412,
    "avg_promo_usage_rate": 0.5231,
    "avg_transaction_velocity": 9.812,
    "young_account_fraction": 1.0,
    "edge_type_diversity": 0.75,
    "avg_order_value": 1612.34,
    "size": 9
  },
  "evidence": [
    {
      "account_a": 1688,
      "account_b": 3781,
      "shared_identifiers": ["shared_device", "shared_ip"],
      "combined_weight": 1.7
    }
  ]
}
```

### `GET /clusters/{community_id}/graph`

Cytoscape.js elements (nodes + edges) for the cluster network specimen.

```json
{
  "community_id": 3720,
  "elements": [
    { "data": { "id": "acc_1688", "label": "#1688", "type": "account" }, "classes": "account-node" },
    { "data": { "id": "hub_1688_3781_shared_device", "label": "DEVICE", "type": "identifier" }, "classes": "identifier-node" }
  ],
  "node_count": 9,
  "edge_count": 20
}
```

### `GET /metrics`

Ring-level precision/recall at all three configured thresholds (0.30, 0.50, 0.70).

```json
{
  "model": "baseline",
  "thresholds": {
    "0.3": { "score_threshold": 0.3, "precision": 0.031, "recall": 0.54, "f1": 0.058, "true_positives": 27, "false_positives": 850, "false_negatives": 23 },
    "0.5": { "score_threshold": 0.5, "precision": 1.0,   "recall": 0.24, "f1": 0.387, "true_positives": 12, "false_positives": 0,   "false_negatives": 38 },
    "0.7": { "score_threshold": 0.7, "precision": 1.0,   "recall": 0.08, "f1": 0.148, "true_positives": 4,  "false_positives": 0,   "false_negatives": 46 }
  }
}
```

### `GET /fp-cost`

False-positive cost table across thresholds.

```json
[
  { "threshold": 0.3, "flagged_clusters": 877, "precision": 0.031, "recall": 0.54, "f1": 0.058, "true_positives": 27, "false_positives": 850, "false_negatives": 23, "legitimate_accounts_flagged": 2919, "estimated_fp_cost_usd": 72975.0 },
  { "threshold": 0.5, "flagged_clusters": 12,  "precision": 1.0,   "recall": 0.24, "f1": 0.387, "true_positives": 12, "false_positives": 0,   "false_negatives": 38, "legitimate_accounts_flagged": 24,   "estimated_fp_cost_usd": 600.0 },
  { "threshold": 0.7, "flagged_clusters": 4,   "precision": 1.0,   "recall": 0.08, "f1": 0.148, "true_positives": 4,  "false_positives": 0,   "false_negatives": 46, "legitimate_accounts_flagged": 0,    "estimated_fp_cost_usd": 0.0 }
]
```

### `GET /dataset-stats`

Summary statistics about the generated dataset.

```json
{
  "total_accounts": 50000,
  "fraud_ring_accounts": 614,
  "fraud_ring_pct": 1.23,
  "total_rings": 50,
  "total_transactions": 204831,
  "total_edges": 2847,
  "total_communities": 1240,
  "dataset_label": "Synthetic (injected fraud rings)"
}
```

### `GET /`

Health check.

```json
{ "service": "ARGUS API", "version": "1.0.0", "docs": "/docs" }
```

---

## Testing

```bash
python -m pytest tests/ -v
```

Expected output: **13 passed**.

| Test class | Coverage |
|---|---|
| `TestGraphBuilder` | `_iou()` — identical sets, disjoint sets, partial overlap, empty sets |
| `TestRiskScorer` | Score in valid [0,1] range; high-risk features → high score; low-risk → low score; weights sum to 1.0 |
| `TestDataGenerator` | `_clip_rate()` bounds; `_positive()` non-negativity |
| `TestEvaluation` | Perfect IoU match; below-threshold no-match; false positive detection |

All 13 tests exercise real functions against real computations. There are no mocked return values in the test suite.

---

## Known Limitations

### Synthetic Data Only
All pipeline runs use `data/generator.py` to produce a synthetic dataset of 50,000 accounts with 50 injected ground-truth fraud rings. There is no live BFSI data connection. Performance numbers (100% precision at threshold 0.50, 24% recall) reflect this synthetic baseline and will not transfer directly to production data without re-tuning.

### Baseline Detection Only (Louvain)
The production-facing path uses the Louvain community detection baseline. The GraphSAGE GNN module (`detection/gnn_model.py`) is a stretch goal that requires `torch` and `torch-geometric` — neither is installed in the default environment. Running without `--skip-gnn` will exit with code 1 and a clear install instruction.

### Recall at High Precision
At threshold 0.50 (100% precision), recall is 24% — ARGUS catches 12 of 50 injected rings. The remaining 38 rings either did not form dense enough communities to be detected by Louvain at the current resolution, or shared too few identifiers to be reliably distinguished. Lowering the threshold to 0.30 increases recall to 54% but introduces significant false-positive cost ($72,975 in manual review overhead at $25/account).

### No Authentication or Rate Limiting
The FastAPI backend has CORS open to all origins (`allow_origins=["*"]`). Tighten to `http://localhost:5173` before any deployment outside local development.
