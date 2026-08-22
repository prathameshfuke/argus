import React from 'react';
import ClusterGraph from './ClusterGraph';

export default function EvidenceWorkspace({ detail, graphData, loading }) {
  if (loading) {
    return (
      <div className="evidence-workspace" aria-busy="true" aria-label="Loading cluster evidence dossier">
        <div className="evidence-panel">
          <div className="evidence-panel-header">
            <div>
              <div className="skeleton-pulse" style={{ width: '120px', height: '12px', marginBottom: '8px' }}></div>
              <div className="skeleton-pulse" style={{ width: '180px', height: '24px' }}></div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div className="skeleton-pulse" style={{ width: '60px', height: '32px', marginBottom: '4px', marginLeft: 'auto' }}></div>
              <div className="skeleton-pulse" style={{ width: '80px', height: '12px', marginLeft: 'auto' }}></div>
            </div>
          </div>
        </div>

        <div className="evidence-panel">
          <div className="evidence-panel-header">
            <div className="skeleton-pulse" style={{ width: '200px', height: '12px' }}></div>
          </div>
          <div className="evidence-panel-body" style={{ padding: 0 }}>
            <div className="skeleton-pulse skeleton-graph"></div>
          </div>
        </div>

        <div className="evidence-panel">
          <div className="evidence-panel-header">
            <div className="skeleton-pulse" style={{ width: '220px', height: '12px' }}></div>
          </div>
          <div className="evidence-panel-body">
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              {[1, 2, 3, 4, 5].map((i) => (
                <div key={i} className="skeleton-pulse" style={{ height: '28px', width: '100%' }}></div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (!detail) {
    return (
      <div className="evidence-panel">
        <div className="empty-state">
          <svg className="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <path d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5" strokeWidth="1.5" strokeLinecap="round" />
          </svg>
          <div className="empty-state-title">Select a Cluster</div>
          <div className="empty-state-sub">
            Click on any community row from the triage list to inspect its graph specimen, score breakdown, and shared edge evidence.
          </div>
        </div>
      </div>
    );
  }

  const { community_id, risk_score, risk_tier, size, features = {}, evidence = [], members = [] } = detail;

  const drivers = [
    { label: 'Cluster Edge Density', value: features.density || 0, max: 1.0, fmt: (v) => v.toFixed(3) },
    { label: 'Avg. Refund Rate', value: features.avg_refund_rate || 0, max: 0.5, fmt: (v) => (v * 100).toFixed(1) + '%' },
    { label: 'Avg. Promo Usage Rate', value: features.avg_promo_usage_rate || 0, max: 0.5, fmt: (v) => (v * 100).toFixed(1) + '%' },
    { label: 'Avg. Transaction Velocity', value: features.avg_transaction_velocity || 0, max: 10, fmt: (v) => v.toFixed(1) + '/mo' },
    { label: 'Young Account Ratio', value: features.young_account_fraction || 0, max: 1.0, fmt: (v) => (v * 100).toFixed(0) + '%' },
  ];

  return (
    <div className="evidence-workspace">
      {/* Overview header panel */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div>
            <div className="evidence-panel-title">EVIDENCE DOSSIER</div>
            <div style={{ fontFamily: 'var(--font-display)', fontSize: '22px', fontWeight: 600, color: 'var(--ink-navy)' }}>
              Community #{community_id}
            </div>
          </div>

          <div style={{ textAlign: 'right' }}>
            <div className={`row-score ${risk_tier}`} style={{ fontSize: '28px' }}>
              {risk_score.toFixed(2)}
            </div>
            <div className={`row-tier-label ${risk_tier}`}>
              {risk_tier?.toUpperCase()} RISK
            </div>
          </div>
        </div>
      </div>

      {/* Network Graph Specimen */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">TOPOLOGY SPECIMEN (CYTOSCAPE.JS)</div>
          <div className="row-meta">{size} Accounts • {evidence.length} Evidence Edges</div>
        </div>
        <div className="evidence-panel-body" style={{ padding: 0 }}>
          {graphData && graphData.elements ? (
            <ClusterGraph
              elements={graphData.elements}
              communityId={community_id}
              nodeCount={size}
              edgeCount={evidence.length}
            />
          ) : (
            <div className="spinner"><div className="spinner-ring"></div></div>
          )}
        </div>
      </div>

      {/* Score Drivers Breakdown */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">SCORE DECOMPOSITION DRIVERS</div>
        </div>
        <div className="evidence-panel-body">
          <div className="score-driver-list">
            {drivers.map((d) => {
              const pct = Math.min(100, Math.max(5, (d.value / d.max) * 100));
              return (
                <div key={d.label} className="score-driver">
                  <div className="driver-label">{d.label}</div>
                  <div className="driver-value">{d.fmt(d.value)}</div>
                  <div className="driver-bar-track">
                    <div
                      className="driver-bar-fill"
                      style={{
                        width: `${pct}%`,
                        background: risk_tier === 'high' ? 'var(--vermilion)' : 'var(--saffron)',
                      }}
                    ></div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Shared Edge Evidence Table */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">SHARED-IDENTIFIER EVIDENCE TRAIL ({evidence.length})</div>
        </div>
        <div className="evidence-panel-body">
          {evidence.length === 0 ? (
            <div className="row-meta">No edge evidence recorded.</div>
          ) : (
            <div className="evidence-row-list">
              {evidence.slice(0, 15).map((e, idx) => (
                <div key={idx} className="evidence-row">
                  <div className="evidence-account-id">
                    #{e.account_a} ↔ #{e.account_b}
                  </div>
                  <div className="row-evidence">
                    {(e.shared_identifiers || []).map((t) => (
                      <span key={t} className="edge-type-chip device" style={{ fontSize: '9px' }}>
                        {t.replace('shared_', '').toUpperCase()}
                      </span>
                    ))}
                  </div>
                  <div className="evidence-weight">
                    Weight: {(e.combined_weight || 1.0).toFixed(2)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Member IDs Grid */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">MEMBER ACCOUNT DOSSIER ({members.length})</div>
        </div>
        <div className="evidence-panel-body">
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
            {members.map((id) => (
              <span
                key={id}
                style={{
                  fontFamily: 'var(--font-mono)',
                  fontSize: '11px',
                  padding: '3px 8px',
                  borderRadius: '3px',
                  background: 'var(--paper)',
                  border: '1px solid var(--ledger-rule)',
                  color: 'var(--ink-navy)',
                }}
              >
                #{id}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
