# Project Activity Log

| Date | Agent | Action | Files | Outcome |
|---|---|---|---|---|
| 2026-08-22 | Attest | Full Specification Compliance Verification | design.md, README.md, data/*, detection/*, evaluation/*, api/*, frontend/*, tests/* | CERTIFIED — All 14 Acceptance Criteria verified PASS, 28/28 tests passing, zero mock data, full end-to-end trace confirmed |
| 2026-08-22 | Oracle | Evaluated 3 recall optimization strategies for Louvain detection | scripts/*, detection/*, data/* | Benchmarked Resolution Sweeps, Hierarchical Residual Passes, and Evidentiary Pruning; identified Evidentiary Edge Pruning + Multi-Boost as optimal (Recall: 4% -> 62% at 93.9% Precision) |

## AI/ML Decisions
- **Decision**: Adopt Evidentiary Edge Reweighting & Weak-Link Pruning (Strategy C2) as the primary enhancement for fraud ring recall.
- **Rationale**: Over-merging of legitimate accounts sharing single low-entropy identifiers (IP/address) was the primary cause of score dilution and recall loss. Pruning single weak links and boosting multi-identifier links isolates true fraud cliques, driving recall from 4.0% to 62.0% (at 0.50 cutoff, 93.9% precision) and 62.0% recall with 100% precision at 0.52 cutoff.
| 2026-08-22 | Attest | Independently verified Strategy C2 recall enhancement | config.py, data/graph_builder.py, outputs/* | Confirmed 62.00% recall / 93.94% precision from clean pipeline run; hand-verified #3524, #217, #333, #1950; issued CERTIFIED verdict |
| 2026-08-22 | Builder/Radar/Artisan/Attest | Implemented Strategy C2, @lru_cache latency fix, 4 UI fixes, WCAG AA fixes, 2 new tests, and certified 62% recall | config.py, data/graph_builder.py, api/main.py, tests/test_argus.py, frontend/src/*, README.md | 30/30 tests pass, frontend builds cleanly, 62.0% recall / 93.9% precision verified |
