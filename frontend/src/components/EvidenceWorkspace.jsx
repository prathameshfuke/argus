import React, { useState, useMemo } from 'react';
import ClusterGraph from './ClusterGraph';

export default function EvidenceWorkspace({ detail, graphData, loading }) {
  const [expandedTrails, setExpandedTrails] = useState(new Set([0])); // First trail expanded by default
  const [focusedPair, setFocusedPair] = useState(null);
  const [evidenceSearch, setEvidenceSearch] = useState('');
  const [evidenceTypeFilter, setEvidenceTypeFilter] = useState('ALL');
  const [evidenceLimit, setEvidenceLimit] = useState(20);
  const [memberViewMode, setMemberViewMode] = useState('table'); // 'table' | 'compact'
  const [memberSearch, setMemberSearch] = useState('');
  const [triageStatus, setTriageStatus] = useState('pending'); // 'pending' | 'escalated' | 'confirmed' | 'cleared'
  const [copyFeedback, setCopyFeedback] = useState(null);

  const community_id = detail?.community_id;
  const risk_score = detail?.risk_score ?? 0;
  const risk_tier = detail?.risk_tier ?? 'low';
  const size = detail?.size ?? 0;
  const features = detail?.features ?? {};
  const evidence = detail?.evidence ?? [];
  const members = detail?.members ?? [];
  const member_details = detail?.member_details ?? {};

  // Filter evidence trails
  const filteredEvidence = useMemo(() => {
    const evList = detail?.evidence || [];
    if (evList.length === 0) return [];
    return evList.filter((e) => {
      const searchMatch =
        !evidenceSearch ||
        String(e.account_a).includes(evidenceSearch.trim()) ||
        String(e.account_b).includes(evidenceSearch.trim()) ||
        (e.shared_identifiers || []).some((t) => t.toLowerCase().includes(evidenceSearch.toLowerCase())) ||
        (e.identifier_details || []).some((idItem) =>
          String(idItem.display_value || '').toLowerCase().includes(evidenceSearch.toLowerCase())
        );

      const typeMatch =
        evidenceTypeFilter === 'ALL' ||
        (e.shared_identifiers || []).includes(evidenceTypeFilter);

      return searchMatch && typeMatch;
    });
  }, [detail, evidenceSearch, evidenceTypeFilter]);

  const displayedEvidence = useMemo(() => {
    if (evidenceLimit === 'all') return filteredEvidence;
    return filteredEvidence.slice(0, Number(evidenceLimit));
  }, [filteredEvidence, evidenceLimit]);

  // Filter member accounts
  const filteredMembers = useMemo(() => {
    const memList = detail?.members || [];
    if (!memberSearch.trim()) return memList;
    return memList.filter((id) => String(id).includes(memberSearch.trim()));
  }, [detail, memberSearch]);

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
                <div key={i} className="skeleton-pulse" style={{ height: '36px', width: '100%' }}></div>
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

  // Toggle single trail accordion
  const toggleTrail = (idx) => {
    setExpandedTrails((prev) => {
      const next = new Set(prev);
      if (next.has(idx)) {
        next.delete(idx);
      } else {
        next.add(idx);
      }
      return next;
    });
  };

  const expandAllTrails = () => {
    const all = new Set(evidence.map((_, i) => i));
    setExpandedTrails(all);
  };

  const collapseAllTrails = () => {
    setExpandedTrails(new Set());
  };

  // Focus a specific account pair in Cytoscape
  const handleFocusPair = (e, accA, accB) => {
    e.stopPropagation();
    if (focusedPair?.accountA === accA && focusedPair?.accountB === accB) {
      setFocusedPair(null);
    } else {
      setFocusedPair({ accountA: accA, accountB: accB });
    }
  };

  // Node click in graph focuses that account in evidence trails
  const handleGraphNodeClick = (nodeData) => {
    if (nodeData.type === 'account') {
      const rawId = parseInt(nodeData.id.replace('acc_', ''), 10);
      setEvidenceSearch(String(rawId));
    }
  };

  // Benchmark drivers compared to normal platform baselines
  const drivers = [
    {
      label: 'Cluster Edge Density',
      value: features.density || 0,
      baseline: '0.050 normal',
      max: 1.0,
      fmt: (v) => v.toFixed(3),
      riskDelta: `${((features.density || 0) * 100).toFixed(0)}% interconnectedness`,
    },
    {
      label: 'Avg. Refund Rate',
      value: features.avg_refund_rate || 0,
      baseline: '5.0% baseline',
      max: 0.5,
      fmt: (v) => (v * 100).toFixed(1) + '%',
      riskDelta: `${(((features.avg_refund_rate || 0) / 0.05)).toFixed(1)}x platform average`,
    },
    {
      label: 'Avg. Promo Usage Rate',
      value: features.avg_promo_usage_rate || 0,
      baseline: '10.0% baseline',
      max: 0.5,
      fmt: (v) => (v * 100).toFixed(1) + '%',
      riskDelta: `${(((features.avg_promo_usage_rate || 0) / 0.10)).toFixed(1)}x promo frequency`,
    },
    {
      label: 'Avg. Transaction Velocity',
      value: features.avg_transaction_velocity || 0,
      baseline: '4.0 /mo baseline',
      max: 15.0,
      fmt: (v) => v.toFixed(1) + ' tx/mo',
      riskDelta: `${(((features.avg_transaction_velocity || 0) / 4.0)).toFixed(1)}x burst velocity`,
    },
    {
      label: 'Young Account Ratio (<90d)',
      value: features.young_account_fraction || 0,
      baseline: '16.7% baseline',
      max: 1.0,
      fmt: (v) => (v * 100).toFixed(0) + '%',
      riskDelta: features.young_account_fraction > 0.5 ? 'Coordinated genesis burst' : 'Mixed aged cohort',
    },
    {
      label: 'Edge Type Diversity',
      value: features.edge_type_diversity || 0,
      baseline: 'Single channel',
      max: 1.0,
      fmt: (v) => (v * 100).toFixed(0) + '%',
      riskDelta: `${(e => e > 0.5 ? 'Multi-identifier corroborated' : 'Standard link')(features.edge_type_diversity || 0)}`,
    },
  ];

  const handleExportJSON = () => {
    const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(detail, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute('href', dataStr);
    downloadAnchor.setAttribute('download', `argus_community_${community_id}_dossier.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  const handleCopySummary = () => {
    const summary = `ARGUS Dossier | Community #${community_id} | Risk: ${risk_score.toFixed(2)} (${risk_tier.toUpperCase()}) | Accounts: ${size} | Evidence Edges: ${evidence.length} | Density: ${features.density?.toFixed(3)}`;
    navigator.clipboard?.writeText(summary);
    setCopyFeedback('Dossier summary copied to clipboard!');
    setTimeout(() => setCopyFeedback(null), 2500);
  };

  return (
    <div className="evidence-workspace">
      {/* 1. Overview Dossier Header Panel */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div>
            <div className="evidence-panel-title">EVIDENCE DOSSIER &amp; COLLUSION PROFILE</div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--sp-3)', marginTop: '2px' }}>
              <div style={{ fontFamily: 'var(--font-display)', fontSize: '24px', fontWeight: 600, color: 'var(--ink-navy)' }}>
                Community #{community_id}
              </div>
              <span className={`badge ${risk_tier === 'high' ? 'badge-defense' : 'badge-synthetic'}`} style={{ fontSize: '11px' }}>
                {size} ACCOUNTS • {evidence.length} TRAILS
              </span>
            </div>
          </div>

          <div style={{ textAlign: 'right' }}>
            <div className={`row-score ${risk_tier}`} style={{ fontSize: '32px' }}>
              {risk_score.toFixed(2)}
            </div>
            <div className={`row-tier-label ${risk_tier}`}>
              {risk_tier?.toUpperCase()} RISK CLASSIFICATION
            </div>
          </div>
        </div>

        {/* Quick Dossier Telemetry Ribbon */}
        <div className="dossier-telemetry-ribbon">
          <div className="telemetry-item">
            <span className="telemetry-label">Density</span>
            <span className="telemetry-value">{(features.density || 0).toFixed(3)}</span>
          </div>
          <div className="telemetry-item">
            <span className="telemetry-label">Avg. Refund</span>
            <span className="telemetry-value">{((features.avg_refund_rate || 0) * 100).toFixed(1)}%</span>
          </div>
          <div className="telemetry-item">
            <span className="telemetry-label">Avg. Promo</span>
            <span className="telemetry-value">{((features.avg_promo_usage_rate || 0) * 100).toFixed(1)}%</span>
          </div>
          <div className="telemetry-item">
            <span className="telemetry-label">Avg. Velocity</span>
            <span className="telemetry-value">{(features.avg_transaction_velocity || 0).toFixed(1)} tx/mo</span>
          </div>
          <div className="telemetry-item">
            <span className="telemetry-label">Young Ratio</span>
            <span className="telemetry-value">{((features.young_account_fraction || 0) * 100).toFixed(0)}%</span>
          </div>
          <div className="telemetry-item">
            <span className="telemetry-label">Avg. Order</span>
            <span className="telemetry-value">₹{(features.avg_order_value || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}</span>
          </div>
        </div>

        {/* Triage Review Bar */}
        <div className="dossier-action-bar">
          <div className="triage-status-group">
            <span className="triage-status-label">Investigation Disposition:</span>
            <button
              className={`triage-status-btn ${triageStatus === 'pending' ? 'active-pending' : ''}`}
              onClick={() => setTriageStatus('pending')}
            >
              Pending Review
            </button>
            <button
              className={`triage-status-btn ${triageStatus === 'escalated' ? 'active-escalated' : ''}`}
              onClick={() => setTriageStatus('escalated')}
            >
              Escalate to Senior Analyst
            </button>
            <button
              className={`triage-status-btn ${triageStatus === 'confirmed' ? 'active-confirmed' : ''}`}
              onClick={() => setTriageStatus('confirmed')}
            >
              Confirmed Fraud Ring
            </button>
            <button
              className={`triage-status-btn ${triageStatus === 'cleared' ? 'active-cleared' : ''}`}
              onClick={() => setTriageStatus('cleared')}
            >
              Dismiss (Benign Cluster)
            </button>
          </div>

          <div style={{ display: 'flex', gap: 'var(--sp-2)' }}>
            <button className="docket-preset" onClick={handleCopySummary} title="Copy dossier summary text">
              Copy Summary
            </button>
            <button className="docket-preset" onClick={handleExportJSON} title="Download complete cluster JSON">
              Export Dossier JSON
            </button>
          </div>
        </div>
        {copyFeedback && (
          <div style={{ padding: '6px 16px', background: 'var(--teal-08)', color: 'var(--teal)', fontSize: '11px', fontFamily: 'var(--font-mono)' }}>
            ✓ {copyFeedback}
          </div>
        )}
      </div>

      {/* 2. Network Topology Specimen (Cytoscape.js) */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div>
            <div className="evidence-panel-title">TOPOLOGY SPECIMEN (CYTOSCAPE.JS INTERACTIVE)</div>
            <div className="row-meta" style={{ marginTop: '2px' }}>
              {size} Member Accounts • {evidence.length} Cross-Identifier Links
              {focusedPair && (
                <span style={{ marginLeft: '12px', color: 'var(--vermilion)', fontWeight: 600 }}>
                  [Focusing Pair #{focusedPair.accountA} ↔ #{focusedPair.accountB}]
                </span>
              )}
            </div>
          </div>
          {focusedPair && (
            <button
              className="docket-preset"
              onClick={() => setFocusedPair(null)}
              style={{ fontSize: '10px', padding: '2px 8px' }}
            >
              Clear Graph Focus
            </button>
          )}
        </div>
        <div className="evidence-panel-body" style={{ padding: 0 }}>
          {graphData && graphData.elements ? (
            <ClusterGraph
              elements={graphData.elements}
              communityId={community_id}
              nodeCount={size}
              edgeCount={evidence.length}
              focusedPair={focusedPair}
              onNodeClick={handleGraphNodeClick}
            />
          ) : (
            <div className="spinner"><div className="spinner-ring"></div></div>
          )}
        </div>
      </div>

      {/* 3. Score Decomposition Drivers with Platform Baselines */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div>
            <div className="evidence-panel-title">SCORE DECOMPOSITION &amp; ANOMALY BENCHMARKS</div>
            <div className="row-meta">6-feature composite risk formula compared against non-fraud baseline distribution</div>
          </div>
        </div>
        <div className="evidence-panel-body">
          <div className="score-driver-list">
            {drivers.map((d) => {
              const pct = Math.min(100, Math.max(5, (d.value / d.max) * 100));
              return (
                <div key={d.label} className="score-driver">
                  <div>
                    <div className="driver-label">{d.label}</div>
                    <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>
                      Baseline: {d.baseline} • <strong style={{ color: 'var(--vermilion)' }}>{d.riskDelta}</strong>
                    </div>
                  </div>
                  <div className="driver-value">{d.fmt(d.value)}</div>
                  <div className="driver-bar-track">
                    <div
                      className="driver-bar-fill"
                      style={{
                        width: `${pct}%`,
                        background: risk_tier === 'high' ? 'var(--vermilion)' : risk_tier === 'medium' ? 'var(--saffron)' : 'var(--teal)',
                      }}
                    ></div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* 4. SHARED-IDENTIFIER EVIDENCE TRAIL (Interactive & Clickable to Expand) */}
      <div className="evidence-panel">
        <div className="evidence-panel-header" style={{ flexWrap: 'wrap', gap: 'var(--sp-3)' }}>
          <div>
            <div className="evidence-panel-title">
              SHARED-IDENTIFIER EVIDENCE TRAIL ({evidence.length})
            </div>
            <div className="row-meta" style={{ marginTop: '2px' }}>
              Click any trail to expand detailed identifier values, side-by-side account comparison, and risk indicators.
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--sp-2)' }}>
            <button className="docket-preset" onClick={expandAllTrails} style={{ fontSize: '10px' }}>
              Expand All
            </button>
            <button className="docket-preset" onClick={collapseAllTrails} style={{ fontSize: '10px' }}>
              Collapse All
            </button>
          </div>
        </div>

        {/* Search, Filter & Limit Controls */}
        <div className="evidence-filter-bar">
          <div className="evidence-search-box">
            <svg className="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
            <input
              type="text"
              className="evidence-search-input"
              placeholder="Search account ID (#29536) or identifier token..."
              value={evidenceSearch}
              onChange={(e) => setEvidenceSearch(e.target.value)}
            />
            {evidenceSearch && (
              <button className="search-clear-btn" onClick={() => setEvidenceSearch('')}>✕</button>
            )}
          </div>

          <div className="evidence-type-chips">
            {[
              { key: 'ALL', label: 'All Channels' },
              { key: 'shared_device', label: 'Device' },
              { key: 'shared_payment', label: 'Payment' },
              { key: 'shared_ip', label: 'IP Net' },
              { key: 'shared_address', label: 'Address' },
            ].map((chip) => (
              <button
                key={chip.key}
                className={`evidence-filter-chip ${evidenceTypeFilter === chip.key ? 'active' : ''}`}
                onClick={() => setEvidenceTypeFilter(chip.key)}
              >
                {chip.label}
              </button>
            ))}
          </div>

          <div className="evidence-limit-select">
            <span style={{ fontSize: '10px', color: 'var(--ink-40)', fontFamily: 'var(--font-mono)' }}>Show:</span>
            <select
              className="graph-select"
              value={evidenceLimit}
              onChange={(e) => setEvidenceLimit(e.target.value)}
              style={{ padding: '2px 6px', fontSize: '11px' }}
            >
              <option value="10">10 trails</option>
              <option value="20">20 trails</option>
              <option value="50">50 trails</option>
              <option value="all">All ({evidence.length})</option>
            </select>
          </div>
        </div>

        <div className="evidence-panel-body" style={{ padding: 'var(--sp-3)' }}>
          {filteredEvidence.length === 0 ? (
            <div className="empty-state" style={{ padding: 'var(--sp-8)' }}>
              <div className="empty-state-title" style={{ fontSize: '14px' }}>No Evidence Trails Found</div>
              <div className="empty-state-sub">No links match your current search or filter criteria.</div>
            </div>
          ) : (
            <div className="evidence-accordion-list">
              {displayedEvidence.map((e, idx) => {
                const isExpanded = expandedTrails.has(idx);
                const isFocused = focusedPair?.accountA === e.account_a && focusedPair?.accountB === e.account_b;
                const accA = e.account_a_profile || member_details[e.account_a] || {};
                const accB = e.account_b_profile || member_details[e.account_b] || {};
                const sharedIdents = e.shared_identifiers || [];
                const idDetails = e.identifier_details || [];
                const riskFlags = e.risk_flags || [];

                return (
                  <div
                    key={`${e.account_a}_${e.account_b}_${idx}`}
                    className={`evidence-trail-card ${isExpanded ? 'expanded' : ''} ${isFocused ? 'focused' : ''}`}
                  >
                    {/* Clickable Header */}
                    <div
                      className="evidence-trail-header"
                      onClick={() => toggleTrail(idx)}
                      role="button"
                      tabIndex={0}
                      aria-expanded={isExpanded}
                      onKeyDown={(evt) => {
                        if (evt.key === 'Enter' || evt.key === ' ') {
                          evt.preventDefault();
                          toggleTrail(idx);
                        }
                      }}
                    >
                      <div className="trail-chevron">
                        <svg
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                          style={{
                            width: '14px',
                            height: '14px',
                            transform: isExpanded ? 'rotate(90deg)' : 'rotate(0deg)',
                            transition: 'transform 0.15s ease',
                          }}
                        >
                          <polyline points="9 18 15 12 9 6" />
                        </svg>
                      </div>

                      <div className="evidence-account-id" style={{ fontWeight: 600 }}>
                        <span className="account-tag">#{e.account_a}</span>
                        <span className="link-arrow"> ↔ </span>
                        <span className="account-tag">#{e.account_b}</span>
                      </div>

                      <div className="row-evidence" style={{ flex: 1, margin: 0 }}>
                        {sharedIdents.map((t) => (
                          <span
                            key={t}
                            className={`edge-type-chip ${t.replace('shared_', '')}`}
                            style={{ fontSize: '9px' }}
                          >
                            {t.replace('shared_', '').toUpperCase()}
                          </span>
                        ))}
                      </div>

                      <div className="evidence-weight-badge">
                        <span>Weight: {(e.combined_weight || 1.0).toFixed(2)}</span>
                        {e.combined_weight >= 15.0 && <span className="crit-dot" title="Critical evidentiary weight">●</span>}
                      </div>

                      <button
                        className={`trail-action-btn ${isFocused ? 'active' : ''}`}
                        onClick={(evt) => handleFocusPair(evt, e.account_a, e.account_b)}
                        title={isFocused ? 'Clear graph focus' : 'Focus this pair in Cytoscape'}
                      >
                        {isFocused ? 'Focused' : 'Graph Focus'}
                      </button>
                    </div>

                    {/* Expandable Body */}
                    {isExpanded && (
                      <div className="evidence-trail-body">
                        {/* 1. Shared Identifiers Breakdown */}
                        <div className="trail-section">
                          <div className="trail-section-title">SHARED IDENTIFIER TOKENS &amp; ATTRIBUTES</div>
                          <div className="identifier-details-grid">
                            {idDetails.length > 0 ? (
                              idDetails.map((item, idIdx) => (
                                <div key={idIdx} className={`identifier-card ident-${item.category}`}>
                                  <div className="ident-card-header">
                                    <span className="ident-type-badge">{item.label}</span>
                                    <span className="ident-weight-badge">+{item.weight.toFixed(1)} IDF</span>
                                  </div>
                                  <div className="ident-token">{item.display_value}</div>
                                  <div className="ident-confidence">{item.confidence}</div>
                                </div>
                              ))
                            ) : (
                              sharedIdents.map((t, idIdx) => (
                                <div key={idIdx} className="identifier-card">
                                  <div className="ident-card-header">
                                    <span className="ident-type-badge">{t.replace('shared_', '').toUpperCase()}</span>
                                  </div>
                                  <div className="ident-token">Verified Identifier Collision</div>
                                </div>
                              ))
                            )}
                          </div>
                        </div>

                        {/* 2. Side-by-Side Account Dossier Comparison */}
                        <div className="trail-section">
                          <div className="trail-section-title">ACCOUNT DOSSIER COMPARISON (SIDE-BY-SIDE)</div>
                          <div className="comparison-table-wrapper">
                            <table className="comparison-table">
                              <thead>
                                <tr>
                                  <th style={{ width: '30%' }}>Metric / Attribute</th>
                                  <th style={{ width: '35%' }}>Account #{e.account_a}</th>
                                  <th style={{ width: '35%' }}>Account #{e.account_b}</th>
                                </tr>
                              </thead>
                              <tbody>
                                <tr>
                                  <td className="comp-label">Account Age</td>
                                  <td className={accA.account_age_days < 90 ? 'comp-anomaly' : ''}>
                                    {accA.account_age_days ?? '—'} days {accA.account_age_days < 90 && '⚠️ Young'}
                                  </td>
                                  <td className={accB.account_age_days < 90 ? 'comp-anomaly' : ''}>
                                    {accB.account_age_days ?? '—'} days {accB.account_age_days < 90 && '⚠️ Young'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Tx Velocity</td>
                                  <td className={accA.transaction_velocity > 6.0 ? 'comp-anomaly' : ''}>
                                    {accA.transaction_velocity ? `${accA.transaction_velocity} /mo` : '—'}
                                  </td>
                                  <td className={accB.transaction_velocity > 6.0 ? 'comp-anomaly' : ''}>
                                    {accB.transaction_velocity ? `${accB.transaction_velocity} /mo` : '—'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Avg. Order Value</td>
                                  <td>{accA.avg_order_value != null ? `₹${accA.avg_order_value.toLocaleString()}` : '—'}</td>
                                  <td>{accB.avg_order_value != null ? `₹${accB.avg_order_value.toLocaleString()}` : '—'}</td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Refund Rate</td>
                                  <td className={accA.refund_rate > 0.20 ? 'comp-anomaly' : ''}>
                                    {accA.refund_rate != null ? `${(accA.refund_rate * 100).toFixed(1)}%` : '—'}
                                    {accA.refund_rate > 0.20 && ' (Elevated)'}
                                  </td>
                                  <td className={accB.refund_rate > 0.20 ? 'comp-anomaly' : ''}>
                                    {accB.refund_rate != null ? `${(accB.refund_rate * 100).toFixed(1)}%` : '—'}
                                    {accB.refund_rate > 0.20 && ' (Elevated)'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Promo Usage Rate</td>
                                  <td className={accA.promo_usage_rate > 0.40 ? 'comp-anomaly' : ''}>
                                    {accA.promo_usage_rate != null ? `${(accA.promo_usage_rate * 100).toFixed(1)}%` : '—'}
                                    {accA.promo_usage_rate > 0.40 && ' (Abuse Signal)'}
                                  </td>
                                  <td className={accB.promo_usage_rate > 0.40 ? 'comp-anomaly' : ''}>
                                    {accB.promo_usage_rate != null ? `${(accB.promo_usage_rate * 100).toFixed(1)}%` : '—'}
                                    {accB.promo_usage_rate > 0.40 && ' (Abuse Signal)'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Hardware Device ID</td>
                                  <td className={accA.device_id === accB.device_id && accA.device_id != null ? 'comp-match' : ''}>
                                    {accA.device_id != null ? `#${accA.device_id}` : '—'}
                                  </td>
                                  <td className={accA.device_id === accB.device_id && accA.device_id != null ? 'comp-match' : ''}>
                                    {accB.device_id != null ? `#${accB.device_id}` : '—'}
                                    {accA.device_id === accB.device_id && accA.device_id != null && ' (COLLISION)'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Payment ID</td>
                                  <td className={accA.payment_id === accB.payment_id && accA.payment_id != null ? 'comp-match' : ''}>
                                    {accA.payment_id != null ? `#${accA.payment_id}` : '—'}
                                  </td>
                                  <td className={accA.payment_id === accB.payment_id && accA.payment_id != null ? 'comp-match' : ''}>
                                    {accB.payment_id != null ? `#${accB.payment_id}` : '—'}
                                    {accA.payment_id === accB.payment_id && accA.payment_id != null && ' (COLLISION)'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">IP Subnet ID</td>
                                  <td className={accA.ip_id === accB.ip_id && accA.ip_id != null ? 'comp-match' : ''}>
                                    {accA.ip_id != null ? `#${accA.ip_id}` : '—'}
                                  </td>
                                  <td className={accA.ip_id === accB.ip_id && accA.ip_id != null ? 'comp-match' : ''}>
                                    {accB.ip_id != null ? `#${accB.ip_id}` : '—'}
                                    {accA.ip_id === accB.ip_id && accA.ip_id != null && ' (COLLISION)'}
                                  </td>
                                </tr>
                                <tr>
                                  <td className="comp-label">Address ID</td>
                                  <td className={accA.address_id === accB.address_id && accA.address_id != null ? 'comp-match' : ''}>
                                    {accA.address_id != null ? `#${accA.address_id}` : '—'}
                                  </td>
                                  <td className={accA.address_id === accB.address_id && accA.address_id != null ? 'comp-match' : ''}>
                                    {accB.address_id != null ? `#${accB.address_id}` : '—'}
                                    {accA.address_id === accB.address_id && accA.address_id != null && ' (COLLISION)'}
                                  </td>
                                </tr>
                              </tbody>
                            </table>
                          </div>
                        </div>

                        {/* 3. Corroborating Risk Signals */}
                        {riskFlags.length > 0 && (
                          <div className="trail-section">
                            <div className="trail-section-title">CORROBORATING RISK SIGNALS &amp; LINK ANOMALIES</div>
                            <div className="risk-flag-list">
                              {riskFlags.map((flag, fIdx) => (
                                <div key={fIdx} className="risk-flag-item">
                                  <span className="risk-flag-dot">⚠️</span>
                                  <span>{flag}</span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}

          {filteredEvidence.length > displayedEvidence.length && (
            <div style={{ textAlign: 'center', marginTop: 'var(--sp-4)' }}>
              <button
                className="docket-preset"
                onClick={() => setEvidenceLimit('all')}
                style={{ padding: '6px 16px', fontWeight: 600 }}
              >
                Load Remaining {filteredEvidence.length - displayedEvidence.length} Evidence Trails...
              </button>
            </div>
          )}
        </div>
      </div>

      {/* 5. MEMBER ACCOUNT DOSSIER ({members.length}) */}
      <div className="evidence-panel">
        <div className="evidence-panel-header" style={{ flexWrap: 'wrap', gap: 'var(--sp-3)' }}>
          <div>
            <div className="evidence-panel-title">MEMBER ACCOUNT DOSSIER ({members.length})</div>
            <div className="row-meta">Full ledger of accounts partitioned into this collusion community</div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--sp-2)' }}>
            <input
              type="text"
              className="evidence-search-input"
              placeholder="Filter account ID..."
              value={memberSearch}
              onChange={(e) => setMemberSearch(e.target.value)}
              style={{ width: '140px', fontSize: '11px', padding: '3px 8px' }}
            />
            <button
              className={`docket-preset ${memberViewMode === 'table' ? 'active' : ''}`}
              onClick={() => setMemberViewMode('table')}
              style={{ fontSize: '10px' }}
            >
              Table View
            </button>
            <button
              className={`docket-preset ${memberViewMode === 'compact' ? 'active' : ''}`}
              onClick={() => setMemberViewMode('compact')}
              style={{ fontSize: '10px' }}
            >
              Token Grid
            </button>
          </div>
        </div>

        <div className="evidence-panel-body">
          {memberViewMode === 'compact' ? (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px' }}>
              {filteredMembers.map((id) => (
                <button
                  key={id}
                  className="member-token-btn"
                  onClick={() => setEvidenceSearch(String(id))}
                  title={`Filter evidence for Account #${id}`}
                >
                  #{id}
                </button>
              ))}
            </div>
          ) : (
            <div className="comparison-table-wrapper" style={{ maxHeight: '320px', overflowY: 'auto' }}>
              <table className="comparison-table">
                <thead>
                  <tr>
                    <th>Account ID</th>
                    <th>Age</th>
                    <th>Tx Velocity</th>
                    <th>Avg. Order</th>
                    <th>Refund Rate</th>
                    <th>Promo Rate</th>
                    <th>Hardware Device</th>
                    <th>Payment Token</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredMembers.map((id) => {
                    const acc = member_details[id] || {};
                    return (
                      <tr key={id}>
                        <td style={{ fontWeight: 600, color: 'var(--ink-navy)' }}>#{id}</td>
                        <td className={acc.account_age_days < 90 ? 'comp-anomaly' : ''}>
                          {acc.account_age_days != null ? `${acc.account_age_days}d` : '—'}
                        </td>
                        <td className={acc.transaction_velocity > 6.0 ? 'comp-anomaly' : ''}>
                          {acc.transaction_velocity != null ? `${acc.transaction_velocity}/mo` : '—'}
                        </td>
                        <td>{acc.avg_order_value != null ? `₹${acc.avg_order_value.toLocaleString()}` : '—'}</td>
                        <td className={acc.refund_rate > 0.20 ? 'comp-anomaly' : ''}>
                          {acc.refund_rate != null ? `${(acc.refund_rate * 100).toFixed(1)}%` : '—'}
                        </td>
                        <td className={acc.promo_usage_rate > 0.40 ? 'comp-anomaly' : ''}>
                          {acc.promo_usage_rate != null ? `${(acc.promo_usage_rate * 100).toFixed(1)}%` : '—'}
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: '10px' }}>
                          {acc.device_id != null ? `#${acc.device_id}` : '—'}
                        </td>
                        <td style={{ fontFamily: 'var(--font-mono)', fontSize: '10px' }}>
                          {acc.payment_id != null ? `#${acc.payment_id}` : '—'}
                        </td>
                        <td>
                          <button
                            className="docket-preset"
                            style={{ fontSize: '9px', padding: '1px 6px' }}
                            onClick={() => setEvidenceSearch(String(id))}
                          >
                            Filter Trails
                          </button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
