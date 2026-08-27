import React from 'react';

export default function MethodologyView({ config }) {
  const edgeWeights = config?.edge_weights || {
    shared_device: 1.5,
    shared_payment: 1.5,
    shared_ip: 0.6,
    shared_address: 0.4,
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
        <div className="intro-eyebrow">System Architecture &amp; Methodology</div>
        <h1 className="intro-headline">Graph Community Detection &amp; Collusion Risk Scoring</h1>
        <p className="intro-subtext">
          ARGUS operates as a human-in-the-loop triage sentinel. It flags suspicious merchant clusters and generates auditable evidence trails without automated freezing or blocking.
        </p>

        {/* Pipeline Stages Banner */}
        <div className="pipeline-steps-grid">
          <div className="pipeline-step-card">
            <div className="step-badge">STAGE 1</div>
            <div className="step-title">Multigraph Ingestion</div>
            <div className="step-desc">Extract shared device, payment, IP, and address collisions across 50k accounts</div>
          </div>
          <div className="pipeline-step-card">
            <div className="step-badge">STAGE 2</div>
            <div className="step-title">IDF Edge Weighting</div>
            <div className="step-desc">Penalize frequent shared identifiers and apply multi-channel exponential boost</div>
          </div>
          <div className="pipeline-step-card">
            <div className="step-badge">STAGE 3</div>
            <div className="step-title">Louvain Partitioning</div>
            <div className="step-desc">Optimize modularity Q (γ=1.0) to isolate dense, non-overlapping ring communities</div>
          </div>
          <div className="pipeline-step-card">
            <div className="step-badge">STAGE 4</div>
            <div className="step-title">Risk Scoring &amp; Dossier</div>
            <div className="step-desc">Composite 6-feature scoring &amp; interactive evidence compilation for risk analysts</div>
          </div>
        </div>
      </section>

      {/* 1. Multigraph Construction & IDF Formulation */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">1. SHARED-IDENTIFIER MULTIGRAPH &amp; IDF WEIGHTING</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-navy)' }}>
          <p>
            The system constructs an undirected multigraph <code>G = (V, E)</code> where each node <code>v ∈ V</code> represents a merchant account.
            Edges <code>e = (u, v) ∈ E</code> are established whenever two accounts share high-cardinality risk identifiers:
          </p>

          <div className="methodology-grid-2col" style={{ margin: '16px 0' }}>
            <div className="identifier-card ident-device">
              <div className="ident-card-header">
                <span className="ident-type-badge">DEVICE FINGERPRINT (device_id)</span>
                <span className="ident-weight-badge">Weight: {edgeWeights.shared_device?.toFixed(1) ?? '1.5'}</span>
              </div>
              <div className="ident-confidence" style={{ marginTop: '4px' }}>
                High confidence hardware collision. Physical device shared across multiple merchant entities.
              </div>
            </div>

            <div className="identifier-card ident-payment">
              <div className="ident-card-header">
                <span className="ident-type-badge">PAYMENT INSTRUMENT (payment_id)</span>
                <span className="ident-weight-badge">Weight: {edgeWeights.shared_payment?.toFixed(1) ?? '1.5'}</span>
              </div>
              <div className="ident-confidence" style={{ marginTop: '4px' }}>
                High confidence financial collision. Same virtual card, bank token, or billing instrument.
              </div>
            </div>

            <div className="identifier-card ident-ip">
              <div className="ident-card-header">
                <span className="ident-type-badge">IP ADDRESS / SUBNET (ip_id)</span>
                <span className="ident-weight-badge">Weight: {edgeWeights.shared_ip?.toFixed(1) ?? '0.6'}</span>
              </div>
              <div className="ident-confidence" style={{ marginTop: '4px' }}>
                Medium confidence network collision. Common proxy or residential subnet cluster.
              </div>
            </div>

            <div className="identifier-card ident-address">
              <div className="ident-card-header">
                <span className="ident-type-badge">DELIVERY ADDRESS (address_id)</span>
                <span className="ident-weight-badge">Weight: {edgeWeights.shared_address?.toFixed(1) ?? '0.4'}</span>
              </div>
              <div className="ident-confidence" style={{ marginTop: '4px' }}>
                Medium confidence physical destination collision. Shared dropshipping hub or billing address.
              </div>
            </div>
          </div>

          <div style={{ padding: '12px 16px', background: 'var(--paper)', borderRadius: '4px', border: '1px solid var(--ledger-rule)', fontFamily: 'var(--font-mono)', fontSize: '11px', lineHeight: 1.5 }}>
            <strong>IDF Edge Weight Formula:</strong><br />
            {"w(u, v) = [ ∑_{t ∈ shared} base_weight(t) · log( |V| / freq(t) ) ] · (1.5)^( |shared| - 1 )"}
            <div style={{ marginTop: '6px', color: 'var(--ink-60)' }}>
              • Single weak edges (e.g. isolated IP or Address without secondary corroboration) are pruned to eliminate false positives.<br />
              • Multi-identifier overlap receives an exponential 1.5x multi-channel corroboration multiplier.
            </div>
          </div>
        </div>
      </div>

      {/* 2. Louvain Modularity Community Detection */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">2. LOUVAIN MODULARITY OPTIMIZATION</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-navy)' }}>
          <p>
            Modularity optimization via the Louvain algorithm partitions the non-isolated subgraph into densely connected communities.
            Modularity <code>Q</code> quantifies the concentration of links within communities compared to random distribution:
          </p>

          <div style={{ padding: '12px 16px', background: 'var(--paper)', borderRadius: '4px', margin: '14px 0', fontFamily: 'var(--font-mono)', fontSize: '12px', border: '1px solid var(--ledger-rule)' }}>
            {"Q = (1 / 2m) · ∑_{i,j} [ A_{ij} - γ · (k_i · k_j / 2m) ] · δ(c_i, c_j)"}
          </div>

          <p>
            With resolution parameter <code>γ = {resolution.toFixed(2)}</code>, the algorithm avoids over-aggregation, accurately separating distinct fraud rings that may share transient public IP nodes.
          </p>
        </div>
      </div>

      {/* 3. Composite Collusion Risk Scorer */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">3. COMPOSITE 6-FEATURE COLLUSION RISK SCORER</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-navy)' }}>
          <p>
            Every candidate community <code>C</code> extracted by Louvain is scored across 6 weighted behavioral and topological risk dimensions:
          </p>

          <div className="score-driver-list" style={{ margin: '14px 0' }}>
            <div className="score-driver">
              <div>
                <div className="driver-label">1. Cluster Edge Density (30% Weight)</div>
                <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>Internal clique connectivity: 2 · |E_c| / (|V_c| · (|V_c| - 1))</div>
              </div>
              <div className="driver-value">Weight: 0.30</div>
            </div>

            <div className="score-driver">
              <div>
                <div className="driver-label">2. Avg. Refund Rate (25% Weight)</div>
                <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>High return abuse signal (Fraud mean: 35.0% vs Normal: 5.0%)</div>
              </div>
              <div className="driver-value">Weight: 0.25</div>
            </div>

            <div className="score-driver">
              <div>
                <div className="driver-label">3. Avg. Promo Usage Rate (20% Weight)</div>
                <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>Discount coupon / referral exploitation (Fraud mean: 55.0% vs Normal: 10.0%)</div>
              </div>
              <div className="driver-value">Weight: 0.20</div>
            </div>

            <div className="score-driver">
              <div>
                <div className="driver-label">4. Avg. Transaction Velocity (10% Weight)</div>
                <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>Burst ordering rate per month (Fraud: 10.0+ tx/mo vs Normal: 4.0 tx/mo)</div>
              </div>
              <div className="driver-value">Weight: 0.10</div>
            </div>

            <div className="score-driver">
              <div>
                <div className="driver-label">5. Young Account Ratio (10% Weight)</div>
                <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>Fraction of accounts created &lt;90 days ago (genesis burst pattern)</div>
              </div>
              <div className="driver-value">Weight: 0.10</div>
            </div>

            <div className="score-driver">
              <div>
                <div className="driver-label">6. Edge Type Diversity (5% Weight)</div>
                <div className="driver-sub" style={{ fontSize: '10px', color: 'var(--ink-40)' }}>Multi-modal linkage (Device + Payment + IP + Address co-occurrence)</div>
              </div>
              <div className="driver-value">Weight: 0.05</div>
            </div>
          </div>

          <div style={{ padding: '12px 16px', background: 'var(--paper)', borderRadius: '4px', fontFamily: 'var(--font-mono)', fontSize: '11px', border: '1px solid var(--ledger-rule)' }}>
            <strong>Formal Composite Formula:</strong><br />
            {formulaStr}
          </div>
        </div>
      </div>

      {/* 4. Evaluation Harness & Ground-Truth IoU Matching */}
      <div className="evidence-panel">
        <div className="evidence-panel-header">
          <div className="evidence-panel-title">4. EVALUATION HARNESS &amp; GROUND-TRUTH MATCHING (IoU ≥ 0.50)</div>
        </div>
        <div className="evidence-panel-body" style={{ fontSize: '13px', lineHeight: 1.6, color: 'var(--ink-navy)' }}>
          <p>
            To evaluate precision, recall, and false-positive financial cost without relying on noisy heuristics, the system embeds 50 synthetic ground-truth fraud rings of varying sizes (4 to 20 accounts) with realistic identifier overlap and behavioral drift.
          </p>
          <p style={{ marginTop: '8px' }}>
            A predicted community <code>P</code> matches a ground-truth ring <code>G</code> if their Intersection-over-Union satisfies:
          </p>
          <div style={{ padding: '10px 16px', background: 'var(--paper)', borderRadius: '4px', margin: '10px 0', fontFamily: 'var(--font-mono)', fontSize: '12px', border: '1px solid var(--ledger-rule)' }}>
            {"IoU(P, G) = |P ∩ G| / |P ∪ G| ≥ 0.50"}
          </div>
          <p>
            Any flagged community failing this condition is categorized as a <strong>False Positive (FP)</strong>, and each legitimate member account audited is charged at the baseline review cost of <strong>${(config?.fp_cost_per_account_usd ?? 25).toFixed(0)}/review</strong>.
          </p>
        </div>
      </div>
    </div>
  );
}
