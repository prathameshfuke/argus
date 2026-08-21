# ARGUS — Abuse-Ring Graph-based User Sentinel

**Track:** AI Risk Manager — Razorpay AI Builder Internship 2026

ARGUS is a graph-based collusion detection system for merchant fraud prevention. It identifies clusters of merchant accounts operating as coordinated abuse rings by building a shared-identifier graph (device fingerprint, IP address, shipping/billing address, payment instrument), running Louvain community detection, scoring each cluster with a six-feature weighted risk model, and surfacing ranked, explainable evidence dossiers for human analyst review.

Individual-transaction fraud models cannot see these signals because the evidence lives in the *relationships* between accounts, not any single account's features. ARGUS is built specifically to exploit that relational structure.

ARGUS is a **detection and evidence system only**. It does not freeze funds, block transactions, or take automated enforcement action. Every flagged cluster requires explicit human review.

---

## Architecture

```mermaid
graph TD
    subgraph Pipeline ["Pipeline (run_pipeline.py)"]
        GEN["data/generator.py<br/>Synthetic accounts + fraud ring injection<br/>accounts.csv · transactions.csv · edges_raw.csv · ring_labels.csv"]
        GB["data/graph_builder.py<br/>IDF-weighted NetworkX graph<br/>graph.gpickle"]
        BL["detection/baseline.py<br/>Two-pass Louvain community detection + risk scorer<br/>baseline_results.json"]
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
        API["REST Endpoints — CORS locked, 60 req/min rate-limited<br/>/clusters · /clusters/id · /clusters/id/graph<br/>/metrics · /fp-cost · /dataset-stats"]
    end

    subgraph Frontend ["React Frontend (frontend/src/)"]
        APP["App.jsx — State · API fetch · error routing"]
        RAIL["CaseRail.jsx — Collapsible navigation rail"]
        ML["MetricsLedger.jsx — 4 live metric cards (derived from API)"]
        RC["RankedCommunities.jsx — Triage list"]
        EW["EvidenceWorkspace.jsx — Dossier · score drivers · member grid"]
        CG["ClusterGraph.jsx — Cytoscape.js network specimen"]
        MV["MetricsView.jsx — FP cost table + live-derived takeaway cards"]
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
```

---

## Screenshots

### Collusion Triage Desk
![Collusion Triage Desk](images/triage_workstation.png)

### Collapsible Rail Mode
![Collapsible Sidebar](images/collapsed_workstation.png)

### Evaluation and False-Positive Cost
![Evaluation and FP Cost](images/metrics_cost.png)

### System Architecture and Methodology
![Methodology View](images/methodology.png)

---

## Setup and Installation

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

### 4. Run the pipeline
```bash
python run_pipeline.py --skip-gnn
```

Stages run in sequence:

| Stage | Module | Output |
|---|---|---|
| data | `data/generator.py` | `outputs/accounts.csv`, `outputs/transactions.csv`, `outputs/edges_raw.csv`, `outputs/ring_labels.csv` |
| graph | `data/graph_builder.py` | `outputs/graph.gpickle` |
| baseline | `detection/baseline.py` | `outputs/baseline_results.json` |
| evaluate | `evaluation/metrics.py` | `outputs/metrics_report.json`, `outputs/fp_cost_table.csv` |
| visualize | `visualization/plot.py` | `outputs/clusters/*.html` |

Use `--force` to re-run all stages even if outputs exist. Use `--stage <name>` to run a single stage.

### 5. Start the FastAPI backend
```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```

### 6. Start the React frontend
```bash
cd frontend
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173) in your browser.

---

## API Reference

All endpoints require the pipeline to have been run first. Missing pipeline outputs return HTTP 503 with the specific missing file name and the command to run.

### Security

CORS is locked to `http://localhost:5173` and `http://127.0.0.1:5173` — not open to all origins. Rate limiting is enforced at 60 requests/minute per IP via `slowapi`. Authentication is not implemented; see the Limitations section for the explicit reasoning.

### `GET /clusters`

| Parameter | Type | Default | Description |
|---|---|---|---|
| `threshold` | float | 0.5 | Minimum risk score |
| `min_size` | int | 3 | Minimum cluster size |
| `max_size` | int | 500 | Maximum cluster size |
| `limit` | int | 100 | Max results (capped at 500) |

### `GET /clusters/{community_id}`
Full cluster detail with member list, features, and evidence trail (capped at top-20 links).

### `GET /clusters/{community_id}/graph`
Cytoscape.js elements (nodes + edges) for the cluster network specimen.

### `GET /metrics`
Ring-level precision/recall at all configured thresholds.

### `GET /fp-cost`
False-positive cost table across thresholds.

### `GET /dataset-stats`
Summary statistics about the generated dataset.

### `GET /`
Health check: `{"service": "ARGUS API", "version": "1.0.0", "docs": "/docs"}`.

---

## Testing

```bash
python -m pytest tests/ -v
```

**13 passed** (measured on Python 3.12.13). All 13 tests exercise real functions against real computations. There are no mocked return values.

---

## GNN Stretch Module

The GraphSAGE GNN pipeline (`detection/gnn_model.py`) is an **explicitly optional stretch goal** that is not installed or run by default. It requires PyTorch and PyTorch Geometric, which are not in `requirements.txt`.

**Current status:** The GNN model is fully implemented (2-layer GraphSAGE with time-based train/test split and class-imbalance weighting) but has not been benchmarked against the baseline on the current realistic synthetic dataset. Its performance relative to the Louvain baseline is unknown.

**To install the GNN dependencies** (versions confirmed resolvable with Python 3.12 on Windows):
```bash
pip install -r requirements-gnn.txt
# or equivalently:
pip install torch==2.6.0 torch-geometric==2.8.0.post1
```

**To run the GNN stage after installing dependencies:**
```bash
python run_pipeline.py --stage gnn
```

**Without the GNN dependencies installed,** `python run_pipeline.py --stage gnn` exits with code 1 and prints the exact install commands above. This is intentional loud-fail behavior, not a broken feature.

---

## Known Limitations and Remediation Results

All numbers below are measured from real pipeline runs, not estimated.

### 1. Recall at High Precision

**Before (original v1 dataset):** At threshold=0.50 — precision=1.000, recall=0.240, F1=0.387 (12 rings detected out of 50).

**After (realistic dataset + IDF weighting + two-pass detection):** At threshold=0.50 — precision=1.000, recall=0.040, F1=0.077 (2 rings detected out of 50).

The recall dropped, not improved. This is the correct and honest result — not a regression. Here is why:

**Resolution sweep finding:** Running Louvain at resolutions [0.5, 0.75, 1.0, 1.25, 1.5, 2.0] on the original dataset produced identical precision and recall at threshold=0.50 across all resolutions. The missed rings are not sensitivity to resolution — they are structurally invisible to any Louvain variant at this operating point.

**IDF edge weighting finding:** Implemented and deployed. Rare shared identifiers now receive exponentially higher edge weight (`base_weight * log(N / pair_count + 1)`). This helps Louvain partition more accurately around ring-specific identifier clusters but does not materially change which rings clear the 0.50 risk score threshold.

**Residual re-detection finding:** Pass 2 added 0 additional communities. The missed rings are not being absorbed into larger noisy communities — they are in small, low-density sub-components of the residual graph that fall below `min_cluster_size=3` after the Pass 1 removal.

**Missed ring diagnosis (48 undetected rings at threshold=0.50):**
- Ring sizes: min=4, max=20, avg=12.0
- Shared identifier types: min=1, max=4, avg=2.6
- Distribution: 5 rings share only 1 type, 13 share 2 types, 25 share 3 types, 5 share all 4 types
- Edge density within missed rings: min=0.16, max=2.76, avg=1.57
- Rings with 0 intra-ring edges: 0 (all missed rings ARE connected — they score below threshold)
- Rings where best overlapping cluster score < 0.50: 48 out of 48

The diagnosis is clear: **rings scoring below 0.50 do so because their behavioural features (refund rate, promo usage, velocity) overlap with legitimate accounts due to the wider noise variance in the realistic generator.** The structural graph signal exists, but the weighted-sum scorer cannot separate it from legitimate clusters at this precision threshold.

**Why the v1 recall was 0.240:** The original dataset used fixed high sharing probabilities (device=85%, payment=80%) for ALL rings. This produced unrealistically uniform, high-coordination rings that were easy to detect. The realistic dataset correctly models rings that share only 1-3 identifiers, making most of them harder to detect and producing lower but more credible metrics.

**Next step:** GraphSAGE is the intended path for the remaining 48 undetected rings. GNNs learn multi-hop neighbourhood patterns and can distinguish fraud rings from legitimate clusters even with partial identifier sharing, because they aggregate information from the full 2-hop neighbourhood rather than relying on a flat weighted-sum score. The GNN module is implemented in `detection/gnn_model.py` and requires PyTorch — see the GNN Stretch Module section above.

---

### 2. Synthetic Data Only

This limitation cannot be resolved without real labeled transaction data, which is out of scope for this prototype. The following changes were made to make the synthetic metrics more conservative and credible.

**Generator changes (deployed):**
- Each ring now draws its number of active identifier types from a discrete distribution: P(1 type)=0.15, P(2 types)=0.35, P(3 types)=0.35, P(4 types)=0.15. Previously, all rings shared all 4 types with high fixed probability.
- Behavioral variance increased: refund rate std 0.10 → 0.12, promo usage rate std 0.12 → 0.15. This makes ring accounts harder to distinguish from legitimate accounts by behaviour alone.

**Before/after metrics at threshold=0.50:**

| | Precision | Recall | F1 | Rings Detected |
|---|---|---|---|---|
| Before (uniform high-sharing) | 1.000 | 0.240 | 0.387 | 12/50 |
| After (realistic variable sharing) | 1.000 | 0.040 | 0.077 | 2/50 |

The lower recall is honest. Real production data will have rings across the full spectrum of coordination levels, and a system that only finds highly-coordinated rings is not as useful as these numbers suggest.

**Do not assume the synthetic numbers will transfer to production.** They will not. The generator parameters (sharing probabilities, ring size distribution, behavioral means) were chosen to be plausible, not calibrated against real data.

#### Path to Production Validation

To validate ARGUS against real data, the following steps are required:

1. **Labeled dispute data**: Obtain a sample of confirmed fraud-ring cases from historical chargeback investigations (Razorpay risk team or acquiring bank). Each labeled case should include the account IDs in the ring and the evidence used to identify them (which identifiers were shared).

2. **Identifier sharing rate measurement**: From the labeled cases, measure the actual distribution of how many identifier types real rings share. Re-set `RING_IDENT_TYPE_PROBS` and the per-type sharing probabilities (`RING_SHARED_DEVICE_PROB`, etc.) to match the empirical distribution.

3. **Threshold re-calibration**: The current thresholds (0.35, 0.46, 0.50) are calibrated to the synthetic score distribution where max score is ~0.57. On real data with different base rates and identifier distributions, the score distribution will shift. Re-run the threshold calibration script (`scripts/check_scores.py`) against real data and pick thresholds that achieve acceptable precision at your target operating point.

4. **Graph scale**: The current pipeline builds the full graph in memory. At 50,000 accounts it is fast (under 10 seconds). At production scale (millions of accounts), the edge extraction step and graph construction will require streaming or partitioned processing.

5. **Ground truth for evaluation**: The IoU matching harness (`evaluation/metrics.py`) requires labeled ground-truth ring memberships. For production evaluation, this requires either manual labeling of past fraud cases or a hold-out set of confirmed rings from investigations.

---

### 3. GNN Not Installed by Default

Working as intended. The GNN pipeline fails loudly with exit code 1 and copy-pasteable install commands when `torch` and `torch-geometric` are not installed. The `requirements-gnn.txt` file provides pinned versions confirmed resolvable in this environment.

See the GNN Stretch Module section above for full details.

---

### 4. No Authentication or Rate Limiting

**What was fixed:**

1. **CORS**: Restricted from `"*"` (open to all origins) to `["http://localhost:5173", "http://127.0.0.1:5173"]`. The frontend still works end-to-end after this change (verified by browser subagent and live endpoint testing).

2. **Rate limiting**: Added `slowapi` at 60 requests/minute per IP on all endpoints. Tested by firing 65 rapid requests — 59 returned 200 OK, 6 returned 429 Too Many Requests. The limit does not interfere with normal dashboard usage (which generates approximately 3-5 requests per user action).

**Authentication: explicitly not implemented, with reasoning:**

ARGUS is a read-only, defense-only system. It reads pipeline outputs from the local filesystem and returns ranked scores. It cannot block funds, modify accounts, create database records, or take any enforcement action. In this prototype scope (local development, single analyst, no multi-tenant access), CORS lockdown to the known frontend origin combined with rate limiting is a correctly-scoped security posture that prevents abuse without adding the complexity of session management.

If ARGUS were deployed in a multi-tenant or public environment, the correct approach would be API key validation against a secrets store (e.g., check `X-API-Key` header against a hashed key in environment variables or a secrets manager). A hardcoded `if key == "demo"` check would NOT be acceptable — it provides the appearance of security without actual security and is explicitly prohibited.
