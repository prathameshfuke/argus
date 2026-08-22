# Oracle Architecture Journal — ARGUS

## Evaluation & Optimization Insights (Recall Enhancement under Precision Constraint >= 90%)

### Root Cause Analysis of Baseline Recall (4% at threshold 0.50)
- **Topological Over-Merging**: In synthetic merchant ecosystems, legitimate users exhibit natural sharing of low-entropy identifiers (corporate/public IPs, household billing/shipping addresses).
- Global modularity optimization in standard Louvain ($\gamma = 1.00$) greedily aggregates tight fraud cliques (10–20 members) with their loosely connected legitimate neighbors (sharing 1 IP/address link), inflating community sizes by 2×–3×.
- **Score Dilution**: Inclusion of peripheral legitimate nodes cuts community internal edge density in half and dilutes refund/promo rates, dragging the composite risk score below the $0.50$ triage threshold.

### Evaluated Strategies
1. **Resolution Sweep ($\gamma = 0.5 \to 30.0$)**:
   - Higher $\gamma$ penalizes large clusters, raising recall from 4.0% to 24.0% at $\gamma=30.0$ with 100% precision.
2. **Hierarchical Residual Re-Detection (Sub-community Louvain on Size $\ge 15$)**:
   - Decomposes over-merged communities into constituent dense cores. Achieves 36.0% recall, but drops precision to 51.4% due to noisy sub-cliques.
3. **Evidentiary Edge Reweighting & Weak-Link Pruning (Optimal)**:
   - Requiring multiple shared identifiers or high-entropy digital identifiers (device fingerprint, payment instrument) prior to graph partitioning prevents bridge edges to legitimate traffic.
   - Boosts multi-identifier links by $1.5\times$.
   - Yields **62.0% Recall** at **93.9% Precision** (F1 = 0.747) at threshold 0.50, and **62.0% Recall** at **100.0% Precision** (F1 = 0.765) at threshold 0.52.
