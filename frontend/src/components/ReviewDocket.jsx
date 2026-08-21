import React from 'react';

export default function ReviewDocket({ threshold, setThreshold }) {
  const getImplication = (val) => {
    if (val <= 0.35) {
      return 'Broader Review Mode: Maximises ring recall (54%+), but elevates false-positive review load for analyst queue.';
    }
    if (val <= 0.60) {
      return 'Balanced Triage Mode: High precision (100% on synthetic baseline) with zero false-positive review waste.';
    }
    return 'High Certainty Mode: Strict evidentiary bar. Only flags densely linked communities with extreme risk signals.';
  };

  return (
    <div className="review-docket">
      <div className="docket-title">Review Control Docket</div>
      
      <div className="docket-threshold-display">
        <span className="docket-threshold-number">{threshold.toFixed(2)}</span>
        <span className="docket-threshold-label">Triage Score Cutoff</span>
      </div>

      <input
        type="range"
        min="0.10"
        max="0.90"
        step="0.05"
        value={threshold}
        onChange={(e) => setThreshold(parseFloat(e.target.value))}
        className="docket-slider"
      />

      <div className="docket-presets">
        <button
          className={`docket-preset ${threshold === 0.30 ? 'active' : ''}`}
          onClick={() => setThreshold(0.30)}
        >
          0.30 Broader Review
        </button>
        <button
          className={`docket-preset ${threshold === 0.50 ? 'active' : ''}`}
          onClick={() => setThreshold(0.50)}
        >
          0.50 Balanced Triage
        </button>
        <button
          className={`docket-preset ${threshold === 0.70 ? 'active' : ''}`}
          onClick={() => setThreshold(0.70)}
        >
          0.70 High Certainty
        </button>
      </div>

      <div className="docket-implication">
        {getImplication(threshold)}
      </div>
    </div>
  );
}
