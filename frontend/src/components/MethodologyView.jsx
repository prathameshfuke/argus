import React from 'react';

export default function MethodologyView({ config }) {
  const edgeWeights = config?.edge_weights || {
    shared_device: 1.0,
    shared_payment: 0.9,
    shared_ip: 0.7,
    shared_address: 0.5,
  };

  const resolution = config?.louvain_resolution ?? 1.0;

  const scorerWeights = config?.scorer_weights || {
    density: 0.30,
    avg_refund_rate: 0.25,
    avg_promo_usage_rate: 0.20,
    avg_transaction_velocity: 0.10,
    young_account_fraction: 0.10,
    edge_type_diversity: 0.05,
  };

  const formulaStr = `Risk(C) = ${scorerWeights.density.toFixed(2)}·Density + ${scorerWeights.avg_refund_rate.toFixed(2)}·RefundRate + ${scorerWeights.avg_promo_usage_rate.toFixed(2)}·PromoUsage + ${scorerWeights.avg_transaction_velocity.toFixed(2)}·Velocity + ${scorerWeights.young_account_fraction.toFixed(2)}·YoungAccounts + ${scorerWeights.edge_type_diversity.toFixed(2)}·EdgeDiversity`;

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
            <li><strong>Device Fingerprint (device_id):</strong> Weight = {edgeWeights.shared_device.toFixed(1)} (High confidence)</li>
            <li><strong>Payment Instrument (payment_id):</strong> Weight = {edgeWeights.shared_payment.toFixed(1)} (High confidence)</li>
            <li><strong>IP Address (ip_id):</strong> Weight = {edgeWeights.shared_ip.toFixed(1)} (Medium confidence)</li>
            <li><strong>Shipping/Billing Address (address_id):</strong> Weight = {edgeWeights.shared_address.toFixed(1)} (Medium confidence)</li>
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
            With resolution <code>γ = {resolution.toFixed(2)}</code>, Louvain extracts tight clusters corresponding to potential fraud rings without merging separate rings into giant meshes.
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
            {formulaStr}
          </div>
        </div>
      </div>
    </div>
  );
}
