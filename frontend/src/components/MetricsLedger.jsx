import React from 'react';

export default function MetricsLedger({ currentMetrics, totalClusters, threshold, config }) {
  const precision = currentMetrics?.precision != null 
    ? (currentMetrics.precision * 100).toFixed(1) + '%' 
    : '—';
  const recall = currentMetrics?.recall != null 
    ? (currentMetrics.recall * 100).toFixed(1) + '%' 
    : '—';
  const fpCost = currentMetrics?.estimated_fp_cost_usd != null 
    ? '$' + (Number(currentMetrics.estimated_fp_cost_usd) || 0).toLocaleString() 
    : '—';
  const flagged = currentMetrics?.flagged_clusters ?? currentMetrics?.num_flagged_clusters ?? totalClusters ?? '—';
  const unitCost = config?.fp_cost_per_account_usd ?? 25.0;
  const f1Score = currentMetrics?.f1 != null ? currentMetrics.f1.toFixed(3) : '—';
  const tpRings = currentMetrics?.true_positives != null ? `${currentMetrics.true_positives} rings` : '—';
  const fpClusters = currentMetrics?.false_positives != null ? `${currentMetrics.false_positives} FP` : '—';
  const legitAccounts = currentMetrics?.legitimate_accounts_flagged != null ? `${currentMetrics.legitimate_accounts_flagged} accounts` : '—';

  return (
    <div className="metrics-ledger" style={{ gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))' }}>
      <div className="metric-card accent-vermilion">
        <div className="metric-label">Flagged Clusters</div>
        <div className="metric-value">{flagged}</div>
        <div className="metric-sub">Cutoff ≥ {threshold.toFixed(2)} • {totalClusters} active queue</div>
      </div>

      <div className="metric-card accent-teal">
        <div className="metric-label">Precision @ Cutoff</div>
        <div className="metric-value">{precision}</div>
        <div className="metric-sub">{tpRings} TP vs {fpClusters}</div>
      </div>

      <div className="metric-card accent-saffron">
        <div className="metric-label">Recall @ Cutoff</div>
        <div className="metric-value">{recall}</div>
        <div className="metric-sub">{tpRings} / 50 ground truth rings</div>
      </div>

      <div className="metric-card accent-navy">
        <div className="metric-label">Est. FP Review Cost</div>
        <div className="metric-value">{fpCost}</div>
        <div className="metric-sub">{legitAccounts} @ ${unitCost.toFixed(0)}/review</div>
      </div>

      <div className="metric-card accent-teal">
        <div className="metric-label">F1 Optimization Score</div>
        <div className="metric-value">{f1Score}</div>
        <div className="metric-sub">Harmonic precision-recall balance</div>
      </div>
    </div>
  );
}
