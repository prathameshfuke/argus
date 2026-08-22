# Attest Verification Journal — ARGUS

## Specification Patterns
- Dual-spec architecture: `design.md` specifies UI/UX, brand identity, typography, palette, layout, and defense-only interactions. `README.md` specifies data model, multigraph construction, IDF weighting, Louvain modularity, 6-factor composite risk scoring, IoU ring evaluation, and REST API contract.

## Project Verification Insights
- Deterministic data generator (`data/generator.py`) produces reproducible multigraphs and ground-truth labels.
- Dual-layer fail-loud architecture:
  - Missing pipeline artifacts trigger HTTP 503 Service Unavailable with actionable remediation messaging.
  - Optional GNN module (`detection/gnn_model.py`) throws explicit `RuntimeError` instructions when PyTorch Geometric is not installed, preventing silent fallback.
- Bidirectional numerical synchronization across `config.py`, `api/main.py`, and React components verified via automated test suite and live execution.

## Strategy C2 Verification (2026-08-22)
- Re-ran complete pipeline from clean state with Strategy C2 (evidentiary edge pruning + 1.5x multi-boost + calibrated edge weights).
- All 28 unit/integration tests passed (100%).
- Independently audited and hand-verified metrics at threshold 0.50:
  - Total Flagged Clusters: 33
  - True Positives (IoU >= 0.50): 31 (Hand-verified #3524 vs Ring #49 IoU=1.0000, #217 vs Ring #33 IoU=1.0000)
  - False Positives: 2 (Hand-verified #333 vs Ring #12 IoU=0.4211, #1950 non-ring triad IoU=0.0000)
  - False Negatives: 19
  - Precision: 93.94% (31/33)
  - Recall: 62.00% (31/50)
  - F1 Score: 0.7470
- Hand-verified exact floating-point arithmetic matching for risk scorer formulas.
- Verdict: **CERTIFIED**
