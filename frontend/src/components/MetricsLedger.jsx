import React from 'react';

export default function MetricsLedger({ currentMetrics, totalClusters, threshold, config }) {
  const precision = currentMetrics ? (currentMetrics.precision * 100).toFixed(1) + '%' : '—';
  const recall = currentMetrics ? (currentMetrics.recall * 100).toFixed(1) + '%' : '—';
  const fpCost = currentMetrics 
    ? '$' + (currentMetrics.estimated_fp_cost_usd || 0).toLocaleString() 
    : '—';
  const flagged = currentMetrics ? currentMetrics.num_flagged_clusters : totalClusters;
  const unitCost = config?.fp_cost_per_account_usd ?? 25.0;

  return (
    <div className="metrics-ledger">
      <div className="metric-card accent-vermilion">
        <div className="metric-label">Flagged Clusters</div>
        <div className="metric-value">{flagged}</div>
        <div className="metric-sub">Above score threshold {threshold.toFixed(2)}</div>
      </div>

      <div className="metric-card accent-teal">
        <div className="metric-label">Precision @ Threshold</div>
        <div className="metric-value">{precision}</div>
        <div className="metric-sub">True positive cluster ratio</div>
      </div>

      <div className="metric-card accent-saffron">
        <div className="metric-label">Recall @ Threshold</div>
        <div className="metric-value">{recall}</div>
        <div className="metric-sub">Injected fraud rings caught</div>
      </div>

      <div className="metric-card accent-navy">
        <div className="metric-label">Estimated FP Cost</div>
        <div className="metric-value">{fpCost}</div>
        <div className="metric-sub">${unitCost.toFixed(0)} / legit account review</div>
      </div>
    </div>
  );
}
