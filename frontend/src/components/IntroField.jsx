import React from 'react';

export default function IntroField() {
  return (
    <section className="intro-field">
      <div className="intro-eyebrow">Graph-Based Merchant Risk Sentinel</div>
      <h1 className="intro-headline">
        “The signal is in the relationship, not the individual order.”
      </h1>
      <p className="intro-subtext">
        ARGUS identifies clusters of merchant accounts operating as coordinated abuse rings across 
        shared identifiers. Signals are compiled into auditable evidence dossiers for manual risk review.
      </p>
      
      <div className="intro-evidence-inputs">
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#8B2F6E' }}></span>
          <span>Shared Fingerprint (Device)</span>
        </div>
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#1A5C8C' }}></span>
          <span>Shared Network (IP Address)</span>
        </div>
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#6B4A1A' }}></span>
          <span>Shared Address (Shipping/Billing)</span>
        </div>
        <div className="evidence-chip">
          <span className="evidence-chip-dot" style={{ background: '#5A2E8C' }}></span>
          <span>Shared Payment Instrument</span>
        </div>
      </div>
    </section>
  );
}
