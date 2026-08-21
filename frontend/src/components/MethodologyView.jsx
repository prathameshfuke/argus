import React from 'react';

export default function MethodologyView() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--sp-6)' }}>
      <section className="intro-field">
        <div className="intro-eyebrow">System Architecture & Methodology</div>
        <h2 className="intro-headline">Graph Community Detection & Collusion Risk Scoring</h2>
        <p className="intro-subtext">
          ARGUS operates as a human-in-the-loop review desk. It does not perform automated transaction blocking or account freezing.
        </p>
      </section>

      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">1. SHARED-IDENTIFIER GRAPH CONSTRUCTION</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-60)' }}>
          <p>
            The system builds an undirected multigraph <code>G = (V, E)</code> where each node <code>v ∈ V</code> represents a merchant account.
            Edges <code>e = (u, v) ∈ E</code> are established whenever two accounts share a high-cardinality risk identifier:
          </p>
          <ul style={{ margin: '12px 0 12px 24px', fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
            <li><strong>Device Fingerprint (device_id):</strong> Weight = 1.0 (High confidence)</li>
            <li><strong>Payment Instrument (payment_id):</strong> Weight = 0.9 (High confidence)</li>
            <li><strong>IP Address (ip_id):</strong> Weight = 0.5 (Medium confidence)</li>
            <li><strong>Shipping/Billing Address (address_id):</strong> Weight = 0.6 (Medium confidence)</li>
          </ul>
        </div>
      </div>

      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">2. LOUVAIN COMMUNITY DETECTION</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-60)' }}>
          <p>
            Modularity optimization via the Louvain algorithm partitions the non-isolated subgraph into dense communities.
            Modularity <code>Q</code> measures the density of links inside communities compared to links between communities:
          </p>
          <div style={{ padding: '12px', background: 'var(--paper)', borderRadius: '4px', margin: '12px 0', fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
            {"Q = (1 / 2m) * ∑_ij [ A_ij - γ (k_i * k_j / 2m) ] * δ(c_i, c_j)"}
          </div>
          <p>
            With resolution <code>γ = 1.00</code>, Louvain extracts tight clusters corresponding to potential fraud rings without merging separate rings into giant meshes.
          </p>
        </div>
      </div>

      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">3. COMPOSITE COLLUSION RISK SCORER</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-60)' }}>
          <p>
            Each candidate community C is evaluated across 6 weighted behavioral and topological features:
          </p>
          <div style={{ margin: '12px 0', padding: '12px', background: 'var(--paper)', borderRadius: '4px', fontFamily: 'var(--font-mono)', fontSize: '11px' }}>
            <strong>Risk Score Formula:</strong><br />
            {"Risk(C) = 0.30·Density + 0.25·RefundRate + 0.20·PromoUsage + 0.10·Velocity + 0.10·YoungAccounts + 0.05·EdgeDiversity"}
          </div>
        </div>
      </div>
    </div>
  );
}
