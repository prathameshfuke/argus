import React from 'react';

export default function UtilityBar({ activeTab, datasetStats }) {
  const tabTitles = {
    triage: 'Collusion Triage Desk',
    metrics: 'Evaluation & False-Positive Cost',
    methodology: 'Graph Community Methodology',
  };

  return (
    <header className="utility-bar">
      <div className="utility-breadcrumb">
        <span>ARGUS</span>
        <span className="utility-breadcrumb-sep">/</span>
        <span>Workstation</span>
        <span className="utility-breadcrumb-sep">/</span>
        <span>{tabTitles[activeTab] || 'Desk'}</span>
      </div>

      <div className="utility-badges">
        <div className="badge badge-synthetic">
          <span className="badge-dot"></span>
          <span>{datasetStats?.dataset_label || 'SYNTHETIC DATASET'}</span>
        </div>
        <div className="badge badge-defense">
          <span className="badge-dot"></span>
          <span>HUMAN REVIEW ONLY</span>
        </div>
      </div>
    </header>
  );
}
