import React from 'react';

export default function ReviewDocket({ threshold, setThreshold, config, currentMetrics, totalClusters }) {
  const getImplication = (val) => {
    if (val <= 0.35) {
      return 'High-Recall Mode (0.35 Cutoff): Intercepts up to 88.0% of fraud rings, but generates higher manual analyst review load (~1,562 accounts, $39k review cost). Recommended for high-threat escalation periods.';
    }
    if (val <= 0.49) {
      return 'Balanced Triage Mode (0.46 Cutoff): Strong 81.4% precision and 70.0% recall, containing false positive review cost to ~$2,175 (87 accounts). Ideal for daily operations.';
    }
    if (val <= 0.60) {
      return 'Recommended Operating Point (0.50 Cutoff): Maximum precision of 93.9% with only 2 FP clusters and $1,325 review overhead (53 accounts). Minimal analyst queue waste.';
    }
    return 'High-Certainty Tier (>0.60 Cutoff): Ultra-strict threshold targeting only dense, multi-identifier rings with extreme velocity and refund anomalies.';
  };

  const preset1 = config?.eval_thresholds?.[0] ?? 0.35;
  const preset2 = config?.eval_thresholds?.[1] ?? 0.46;
  const preset3 = config?.eval_thresholds?.[2] ?? 0.50;
  const preset4 = 0.65;

  const precisionPct = currentMetrics?.precision != null ? (currentMetrics.precision * 100).toFixed(1) + '%' : '—';
  const recallPct = currentMetrics?.recall != null ? (currentMetrics.recall * 100).toFixed(1) + '%' : '—';
  const fpCostStr = currentMetrics?.estimated_fp_cost_usd != null
    ? '$' + Number(currentMetrics.estimated_fp_cost_usd).toLocaleString()
    : '—';

  return (
    <div className="review-docket">
      <div className="docket-title">Operational Triage Control Docket</div>

      <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', marginBottom: 'var(--sp-2)' }}>
        <div className="docket-threshold-display" style={{ marginBottom: 0 }}>
          <span className="docket-threshold-number">{threshold.toFixed(2)}</span>
          <span className="docket-threshold-label">Triage Score Cutoff</span>
        </div>

        <div style={{ textAlign: 'right', fontFamily: 'var(--font-mono)', fontSize: '11px', color: 'var(--ink-60)' }}>
          <div>Flagged: <strong>{totalClusters ?? currentMetrics?.flagged_clusters ?? '—'} communities</strong></div>
          <div style={{ color: 'var(--teal)', fontSize: '10px' }}>Precision: {precisionPct} • Recall: {recallPct}</div>
        </div>
      </div>

      <input
        type="range"
        min="0.10"
        max="0.85"
        step="0.01"
        value={threshold}
        onChange={(e) => setThreshold(parseFloat(e.target.value))}
        className="docket-slider"
        aria-label="Triage Score Cutoff Slider"
      />

      <div className="docket-presets">
        <button
          className={`docket-preset ${Math.abs(threshold - preset1) < 0.02 ? 'active' : ''}`}
          onClick={() => setThreshold(preset1)}
          title="Threshold 0.35: High Recall Investigation"
        >
          {preset1.toFixed(2)} High Recall
        </button>
        <button
          className={`docket-preset ${Math.abs(threshold - preset2) < 0.02 ? 'active' : ''}`}
          onClick={() => setThreshold(preset2)}
          title="Threshold 0.46: Balanced Operational Mode"
        >
          {preset2.toFixed(2)} Balanced
        </button>
        <button
          className={`docket-preset ${Math.abs(threshold - preset3) < 0.02 ? 'active' : ''}`}
          onClick={() => setThreshold(preset3)}
          title="Threshold 0.50: Recommended Triage Point"
        >
          {preset3.toFixed(2)} Recommended
        </button>
        <button
          className={`docket-preset ${Math.abs(threshold - preset4) < 0.02 ? 'active' : ''}`}
          onClick={() => setThreshold(preset4)}
          title="Threshold 0.65: High Certainty Strict Filter"
        >
          {preset4.toFixed(2)} Strict
        </button>
      </div>

      <div className="docket-live-stats-row">
        <div className="docket-stat-chip">
          <span className="stat-chip-label">Est. FP Review Cost:</span>
          <span className="stat-chip-val" style={{ color: currentMetrics?.estimated_fp_cost_usd > 10000 ? 'var(--vermilion)' : 'var(--teal)' }}>
            {fpCostStr}
          </span>
        </div>
        <div className="docket-stat-chip">
          <span className="stat-chip-label">Legit Accounts Flagged:</span>
          <span className="stat-chip-val">{currentMetrics?.legitimate_accounts_flagged ?? '—'}</span>
        </div>
      </div>

      <div className="docket-implication">
        {getImplication(threshold)}
      </div>
    </div>
  );
}
