import React from 'react';

export default function IntroField({ datasetStats }) {
  const totalAccounts = datasetStats?.total_accounts ? datasetStats.total_accounts.toLocaleString() : '50,000';
  const totalTx = datasetStats?.total_transactions ? datasetStats.total_transactions.toLocaleString() : '200,000';
  const totalRings = datasetStats?.total_rings ?? 50;
  const totalEdges = datasetStats?.total_edges ? datasetStats.total_edges.toLocaleString() : '39,270';
  const totalCommunities = datasetStats?.total_communities ?? 519;

  return (
    <section className="intro-field">
      <div className="intro-header-row">
        <div>
          <div className="intro-eyebrow">Abuse-Ring Graph-based User Sentinel • Workstation</div>
          <h1 className="intro-headline">
            “The signal is in the relationship, not the individual order.”
          </h1>
          <p className="intro-subtext">
            ARGUS identifies clusters of merchant accounts operating as coordinated abuse rings across 
            shared identifiers. Signals are compiled into auditable evidence dossiers for manual risk review.
          </p>
        </div>

        {/* Live Corpus Telemetry Badges */}
        <div className="intro-stats-grid">
          <div className="intro-stat-card">
            <span className="intro-stat-num">{totalAccounts}</span>
            <span className="intro-stat-lbl">Evaluated Accounts</span>
          </div>
          <div className="intro-stat-card">
            <span className="intro-stat-num">{totalTx}</span>
            <span className="intro-stat-lbl">Order Transactions</span>
          </div>
          <div className="intro-stat-card">
            <span className="intro-stat-num">{totalRings} Rings</span>
            <span className="intro-stat-lbl">Injected Ground Truth</span>
          </div>
          <div className="intro-stat-card">
            <span className="intro-stat-num">{totalEdges}</span>
            <span className="intro-stat-lbl">Identifier Edges</span>
          </div>
        </div>
      </div>
      
      <div className="intro-evidence-inputs">
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#8B2F6E' }}></span>
          <span>Shared Fingerprint (Device ID) • Weight 1.5</span>
        </div>
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#5A2E8C' }}></span>
          <span>Shared Payment Instrument • Weight 1.5</span>
        </div>
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#1A5C8C' }}></span>
          <span>Shared Network (IP Subnet) • Weight 0.6</span>
        </div>
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#6B4A1A' }}></span>
          <span>Shared Address (Shipping/Billing) • Weight 0.4</span>
        </div>
        <div className="evidence-chip" style={{ borderStyle: 'dashed' }}>
          <span className="evidence-chip-dot" style={{ background: '#2E6E5B' }}></span>
          <span>Louvain Modularity γ=1.0 • {totalCommunities} Communities Partitioned</span>
        </div>
      </div>
    </section>
  );
}
