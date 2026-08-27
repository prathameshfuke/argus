import React, { useState, useMemo } from 'react';

export default function RankedCommunities({ clusters, selectedId, onSelectCluster, loading }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [tierFilter, setTierFilter] = useState('ALL');
  const [sortBy, setSortBy] = useState('score_desc');
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 20;

  const formatEdgeType = (type) => {
    switch (type) {
      case 'shared_device': return { label: 'DEVICE', class: 'device' };
      case 'shared_payment': return { label: 'PAYMENT', class: 'payment' };
      case 'shared_ip': return { label: 'IP', class: 'ip' };
      case 'shared_address': return { label: 'ADDRESS', class: 'address' };
      default: return { label: type.toUpperCase(), class: 'device' };
    }
  };

  const filteredAndSorted = useMemo(() => {
    if (!clusters) return [];

    let result = clusters.filter((c) => {
      const matchesSearch =
        !searchTerm.trim() ||
        String(c.community_id).includes(searchTerm.trim());

      const matchesTier =
        tierFilter === 'ALL' ||
        c.risk_tier?.toLowerCase() === tierFilter.toLowerCase();

      return matchesSearch && matchesTier;
    });

    result = [...result].sort((a, b) => {
      if (sortBy === 'score_desc') return b.risk_score - a.risk_score;
      if (sortBy === 'score_asc') return a.risk_score - b.risk_score;
      if (sortBy === 'size_desc') return b.size - a.size;
      if (sortBy === 'density_desc') return (b.density || 0) - (a.density || 0);
      if (sortBy === 'refund_desc') return (b.avg_refund_rate || 0) - (a.avg_refund_rate || 0);
      if (sortBy === 'promo_desc') return (b.avg_promo_usage_rate || 0) - (a.avg_promo_usage_rate || 0);
      return 0;
    });

    return result;
  }, [clusters, searchTerm, tierFilter, sortBy]);

  const totalPages = Math.ceil(filteredAndSorted.length / pageSize) || 1;
  const pagedClusters = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return filteredAndSorted.slice(start, start + pageSize);
  }, [filteredAndSorted, currentPage, pageSize]);

  if (loading) {
    return (
      <div className="community-list" aria-busy="true" aria-label="Loading ranked communities">
        {[1, 2, 3, 4, 5, 6].map((i) => (
          <div key={i} className="skeleton-pulse skeleton-row"></div>
        ))}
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

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-2)' }}>
      {/* Community Search & Filter Header */}
      <div className="community-controls-bar">
        <div className="community-search-wrapper">
          <input
            type="text"
            className="evidence-search-input"
            placeholder="Find Community ID..."
            value={searchTerm}
            onChange={(e) => {
              setSearchTerm(e.target.value);
              setCurrentPage(1);
            }}
            style={{ width: '100%', fontSize: '11px', padding: '4px 8px' }}
          />
        </div>

        <div style={{ display: 'flex', gap: 'var(--sp-1)', flexWrap: 'wrap' }}>
          {['ALL', 'high', 'medium', 'low'].map((tier) => (
            <button
              key={tier}
              className={`docket-preset ${tierFilter === tier ? 'active' : ''}`}
              onClick={() => {
                setTierFilter(tier);
                setCurrentPage(1);
              }}
              style={{ fontSize: '10px', padding: '2px 8px' }}
            >
              {tier === 'ALL' ? 'All' : tier.toUpperCase()}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
          <label htmlFor="sort-clusters" style={{ fontSize: '10px', color: 'var(--ink-40)', fontFamily: 'var(--font-mono)' }}>
            Sort:
          </label>
          <select
            id="sort-clusters"
            className="graph-select"
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value)}
            style={{ fontSize: '10px', padding: '2px 4px' }}
          >
            <option value="score_desc">Risk Score ↓</option>
            <option value="size_desc">Cluster Size ↓</option>
            <option value="density_desc">Density ↓</option>
            <option value="refund_desc">Refund Rate ↓</option>
            <option value="promo_desc">Promo Rate ↓</option>
            <option value="score_asc">Risk Score ↑</option>
          </select>
        </div>
      </div>

      {/* Community List */}
      <div className="community-list" role="listbox" aria-label="Ranked fraud risk communities">
        {pagedClusters.map((c, idx) => {
          const isSelected = c.community_id === selectedId;
          const tier = c.risk_tier || 'low';
          const edgeTypes = c.top_edge_types || [];
          const displayedChips = edgeTypes.slice(0, 2);
          const remainingCount = edgeTypes.length - 2;
          const globalRank = (currentPage - 1) * pageSize + idx + 1;

          return (
            <div
              key={c.community_id}
              className={`community-row ${isSelected ? 'selected' : ''}`}
              onClick={() => onSelectCluster(c.community_id)}
              role="option"
              tabIndex={0}
              aria-selected={isSelected}
              aria-label={`Community ${c.community_id}, Risk Score ${c.risk_score.toFixed(2)}, ${tier} risk, ${c.size} accounts`}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  onSelectCluster(c.community_id);
                }
              }}
            >
              <div className="row-rank">#{globalRank}</div>

              <div className="row-body">
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <div className="row-case-id">COMMUNITY #{c.community_id}</div>
                  <span className="row-size-pill">{c.size} Accounts</span>
                </div>

                <div className="row-meta" style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                  <span>Density: <strong>{(c.density || 0).toFixed(3)}</strong></span>
                  <span>Refund: <strong>{((c.avg_refund_rate || 0) * 100).toFixed(0)}%</strong></span>
                  <span>Promo: <strong>{((c.avg_promo_usage_rate || 0) * 100).toFixed(0)}%</strong></span>
                </div>

                <div className="row-evidence">
                  {displayedChips.map((t) => {
                    const meta = formatEdgeType(t);
                    return (
                      <span key={t} className={`edge-type-chip ${meta.class}`}>
                        {meta.label}
                      </span>
                    );
                  })}
                  {remainingCount > 0 && (
                    <span className="chip-more">
                      +{remainingCount} {remainingCount === 1 ? 'type' : 'types'}
                    </span>
                  )}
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

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="community-pagination-bar">
          <button
            className="docket-preset"
            disabled={currentPage === 1}
            onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
            style={{ fontSize: '10px', padding: '2px 8px', opacity: currentPage === 1 ? 0.4 : 1 }}
          >
            ← Previous
          </button>
          <span style={{ fontSize: '11px', fontFamily: 'var(--font-mono)', color: 'var(--ink-60)' }}>
            Page {currentPage} of {totalPages} ({filteredAndSorted.length} communities)
          </span>
          <button
            className="docket-preset"
            disabled={currentPage === totalPages}
            onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
            style={{ fontSize: '10px', padding: '2px 8px', opacity: currentPage === totalPages ? 0.4 : 1 }}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
