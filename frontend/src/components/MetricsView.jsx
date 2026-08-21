import React, { useEffect, useState } from 'react';
import { api } from '../api';

/**
 * MetricsView — Evaluation Harness & False-Positive Cost Analysis
 *
 * Props:
 *   fpCostData {Array} — rows from /fp-cost, already fetched by App.jsx
 *                        Each row: { threshold, flagged_clusters, precision,
 *                          recall, f1, true_positives, false_positives,
 *                          false_negatives, legitimate_accounts_flagged,
 *                          estimated_fp_cost_usd }
 */
export default function MetricsView({ fpCostData, config }) {
  const [metricsError, setMetricsError] = useState(null);
  const [metricsLoading, setMetricsLoading] = useState(true);

  // Fetch /metrics for its model label and confirm the endpoint is live.
  // The FP cost table (the main content) comes from the fpCostData prop,
  // which App.jsx already fetched from /fp-cost.
  useEffect(() => {
    api.metrics()
      .then(() => setMetricsLoading(false))
      .catch((err) => {
        setMetricsError(`Metrics API Error: ${err.message}`);
        setMetricsLoading(false);
      });
  }, []);

  if (metricsLoading) {
    return <div className="spinner"><div className="spinner-ring"></div></div>;
  }

  // Derive operational takeaway values from the real fpCostData prop —
  // never from hardcoded strings.
  const rowAt = (targetThreshold) =>
    (fpCostData || []).find(
      (r) => Math.abs(r.threshold - targetThreshold) < 0.01
    );

  const highPrecisionRow = rowAt(0.50) || (fpCostData && fpCostData[fpCostData.length - 1]);
  const highRecallRow = rowAt(0.35) || rowAt(0.30) || (fpCostData && fpCostData[0]);

  const iouThreshold = config?.iou_match_threshold ?? 0.50;
  const fpCostPerAccount = config?.fp_cost_per_account_usd ?? 25.0;

  const formatPct = (v) => (v !== undefined ? (v * 100).toFixed(1) + '%' : '—');
  const formatCost = (v) =>
    v !== undefined ? '$' + v.toLocaleString(undefined, { maximumFractionDigits: 0 }) : '—';

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-6)' }}>
      {metricsError && (
        <div className="error-banner">[API ERROR] {metricsError}</div>
      )}

      <section className="intro-field">
        <div className="intro-eyebrow">Evaluation Harness &amp; Operational Financials</div>
        <h2 className="intro-headline">Ring-Level Precision, Recall &amp; False-Positive Cost</h2>
        <p className="intro-subtext">
          Evaluation uses Intersection-over-Union (IoU ≥ {iouThreshold.toFixed(2)}) cluster matching against{' '}
          {highPrecisionRow ? highPrecisionRow.true_positives + highPrecisionRow.false_negatives : '—'}{' '}
          injected ground-truth fraud rings.
          False-positive cost is estimated at ${fpCostPerAccount.toFixed(0)} per legitimate account manually reviewed by risk analysts.
        </p>
      </section>

      {/* FP Cost Table — rendered from live fpCostData prop */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">FALSE-POSITIVE COST ANALYSIS (3 THRESHOLDS)</div>
        </div>
        <div className="evidence-panel-body" style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left', fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid var(--ledger-rule)', color: 'var(--ink-40)', fontSize: '10px', textTransform: 'uppercase' }}>
                <th style={{ padding: '8px 12px' }}>Threshold</th>
                <th style={{ padding: '8px 12px' }}>Flagged Clusters</th>
                <th style={{ padding: '8px 12px' }}>Precision</th>
                <th style={{ padding: '8px 12px' }}>Recall</th>
                <th style={{ padding: '8px 12px' }}>F1 Score</th>
                <th style={{ padding: '8px 12px' }}>TP (Rings)</th>
                <th style={{ padding: '8px 12px' }}>FP (Clusters)</th>
                <th style={{ padding: '8px 12px' }}>FN (Rings)</th>
                <th style={{ padding: '8px 12px' }}>Legit Accounts Flagged</th>
                <th style={{ padding: '8px 12px', textAlign: 'right' }}>Est. FP Cost</th>
              </tr>
            </thead>
            <tbody>
              {(fpCostData || []).map((row) => (
                <tr key={row.threshold} style={{ borderBottom: '1px solid var(--ledger-rule)' }}>
                  <td style={{ padding: '10px 12px', fontWeight: 600, color: 'var(--ink-navy)' }}>
                    {row.threshold.toFixed(2)}
                  </td>
                  <td style={{ padding: '10px 12px' }}>{row.flagged_clusters}</td>
                  <td style={{ padding: '10px 12px', color: row.precision === 1.0 ? 'var(--teal)' : 'var(--ink-navy)' }}>
                    {(row.precision * 100).toFixed(1)}%
                  </td>
                  <td style={{ padding: '10px 12px', color: 'var(--saffron)' }}>
                    {(row.recall * 100).toFixed(1)}%
                  </td>
                  <td style={{ padding: '10px 12px' }}>{row.f1.toFixed(3)}</td>
                  <td style={{ padding: '10px 12px' }}>{row.true_positives}</td>
                  <td style={{ padding: '10px 12px' }}>{row.false_positives}</td>
                  <td style={{ padding: '10px 12px' }}>{row.false_negatives}</td>
                  <td style={{ padding: '10px 12px' }}>{row.legitimate_accounts_flagged}</td>
                  <td style={{ padding: '10px 12px', textAlign: 'right', fontWeight: 600, color: row.estimated_fp_cost_usd > 10000 ? 'var(--vermilion)' : 'var(--teal)' }}>
                    {formatCost(row.estimated_fp_cost_usd)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Operational Takeaways — derived from live API data */}
      {(highPrecisionRow || highRecallRow) && (
        <div className="metrics-ledger" style={{ gridTemplateColumns: '1fr 1fr' }}>
          {highPrecisionRow && (
            <div className="metric-card accent-teal" style={{ borderTopWidth: '3px' }}>
              <div className="metric-label">Recommended Triage Operating Point</div>
              <div className="metric-value" style={{ fontSize: '24px', margin: '8px 0' }}>
                Threshold = {highPrecisionRow.threshold.toFixed(2)}
              </div>
              <div className="metric-sub" style={{ fontSize: '12px', lineHeight: 1.5 }}>
                Yields {formatPct(highPrecisionRow.precision)} precision
                ({highPrecisionRow.false_positives} false positive clusters) with{' '}
                {formatCost(highPrecisionRow.estimated_fp_cost_usd)} total FP review cost
                ({highPrecisionRow.legitimate_accounts_flagged} accounts).
              </div>
            </div>
          )}

          {highRecallRow && (
            <div className="metric-card accent-saffron" style={{ borderTopWidth: '3px' }}>
              <div className="metric-label">High-Recall Investigation Mode</div>
              <div className="metric-value" style={{ fontSize: '24px', margin: '8px 0' }}>
                Threshold = {highRecallRow.threshold.toFixed(2)}
              </div>
              <div className="metric-sub" style={{ fontSize: '12px', lineHeight: 1.5 }}>
                Catches {formatPct(highRecallRow.recall)} of all injected fraud rings
                ({highRecallRow.true_positives} rings), but flags{' '}
                {highRecallRow.legitimate_accounts_flagged.toLocaleString()} legitimate accounts
                resulting in {formatCost(highRecallRow.estimated_fp_cost_usd)} in manual review overhead.
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
