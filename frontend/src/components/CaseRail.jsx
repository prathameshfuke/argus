import React from 'react';
import Logo from './Logo';

export default function CaseRail({ activeTab, setActiveTab, collapsed, setCollapsed }) {
  return (
    <aside className={`case-rail ${collapsed ? 'collapsed' : ''}`}>
      <div className="rail-header">
        <Logo collapsed={collapsed} />
        {!collapsed && (
          <button
            className="rail-toggle-btn"
            onClick={() => setCollapsed(true)}
            title="Collapse workstation rail"
            aria-label="Collapse workstation rail"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M15 18l-6-6 6-6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        )}
      </div>

      {!collapsed && <div className="rail-section-label">Workstation</div>}
      <nav className="rail-nav">
        <button
          className={`rail-nav-item ${activeTab === 'triage' ? 'active' : ''}`}
          onClick={() => setActiveTab('triage')}
          data-tooltip="Collusion Triage"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M4 6h16M4 10h16M4 14h10M4 18h7" strokeLinecap="round" />
          </svg>
          {!collapsed && <span>Collusion Triage</span>}
        </button>

        <button
          className={`rail-nav-item ${activeTab === 'metrics' ? 'active' : ''}`}
          onClick={() => setActiveTab('metrics')}
          data-tooltip="Metrics & Cost"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M18 20V10M12 20V4M6 20v-6" strokeLinecap="round" />
          </svg>
          {!collapsed && <span>Metrics & Cost</span>}
        </button>

        {!collapsed && <div className="rail-section-label">Reference</div>}
        <button
          className={`rail-nav-item ${activeTab === 'methodology' ? 'active' : ''}`}
          onClick={() => setActiveTab('methodology')}
          data-tooltip="Methodology"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          {!collapsed && <span>Methodology</span>}
        </button>
      </nav>

      <div className="rail-footer">
        {collapsed ? (
          <button
            className="rail-toggle-btn expand-btn"
            onClick={() => setCollapsed(false)}
            title="Expand workstation rail"
            aria-label="Expand workstation rail"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M9 18l6-6-6-6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        ) : (
          <div className="rail-defense-badge">
            <span className="badge-dot"></span>
            <span>DEFENSE ONLY</span>
          </div>
        )}
      </div>
    </aside>
  );
}
