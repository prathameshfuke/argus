import React from 'react';

export default function RankedCommunities({ clusters, selectedId, onSelectCluster, loading }) {
  if (loading) {
    return (
      <div className="spinner">
        <div className="spinner-ring"></div>
      </div>
    );
  }

  if (!clusters || clusters.length === 0) {
    return (
      <div className="empty-state">
        <svg className="empty-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
        <div className="empty-state-title">No Flagged Clusters</div>
        <div className="empty-state-sub">
          No communities scored above the selected threshold. Lower the cutoff slider to expand review coverage.
        </div>
      </div>
    );
  }

  const formatEdgeType = (type) => {
    switch (type) {
      case 'shared_device': return { label: 'DEVICE', class: 'device' };
      case 'shared_payment': return { label: 'PAYMENT', class: 'payment' };
      case 'shared_ip': return { label: 'IP', class: 'ip' };
      case 'shared_address': return { label: 'ADDRESS', class: 'address' };
      default: return { label: type.toUpperCase(), class: 'device' };
    }
  };

  return (
    <div className="community-list">
      {clusters.map((c, idx) => {
        const isSelected = c.community_id === selectedId;
        const tier = c.risk_tier || 'low';

        return (
          <div
            key={c.community_id}
            className={`community-row ${isSelected ? 'selected' : ''}`}
            onClick={() => onSelectCluster(c.community_id)}
          >
            <div className="row-rank">#{idx + 1}</div>

            <div className="row-body">
              <div className="row-case-id">COMM-ID #{c.community_id}</div>
              <div className="row-meta">
                {c.size} accounts • Density: {(c.density || 0).toFixed(3)}
              </div>
              <div className="row-evidence">
                {(c.top_edge_types || []).map((t) => {
                  const meta = formatEdgeType(t);
                  return (
                    <span key={t} className={`edge-type-chip ${meta.class}`}>
                      {meta.label}
                    </span>
                  );
                })}
              </div>
            </div>

            <div className="row-score-block">
              <div className={`row-score ${tier}`}>
                {c.risk_score.toFixed(2)}
              </div>
              <div className={`row-tier-label ${tier}`}>
                {tier.toUpperCase()} RISK
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
