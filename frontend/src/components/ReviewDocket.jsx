import React from 'react';

export default function ReviewDocket({ threshold, setThreshold, config }) {
  const getImplication = (val) => {
    if (val <= 0.35) {
      return 'Broader Review Mode: Maximises ring recall, but elevates false-positive review load for analyst queue.';
    }
    if (val <= 0.60) {
      return 'Balanced Triage Mode: High precision (100% on synthetic baseline) with zero false-positive review waste.';
    }
    return 'High Certainty Mode: Strict evidentiary bar. Only flags densely linked communities with extreme risk signals.';
  };

  const preset1 = config?.eval_thresholds?.[0] ?? 0.35;
  const preset2 = config?.eval_thresholds?.[2] ?? 0.50;
  const preset3 = 0.70;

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
          className={`docket-preset ${Math.abs(threshold - preset1) < 0.01 ? 'active' : ''}`}
          onClick={() => setThreshold(preset1)}
        >
          {preset1.toFixed(2)} Broader Review
        </button>
        <button
          className={`docket-preset ${Math.abs(threshold - preset2) < 0.01 ? 'active' : ''}`}
          onClick={() => setThreshold(preset2)}
        >
          {preset2.toFixed(2)} Balanced Triage
        </button>
        <button
          className={`docket-preset ${Math.abs(threshold - preset3) < 0.01 ? 'active' : ''}`}
          onClick={() => setThreshold(preset3)}
        >
          {preset3.toFixed(2)} High Certainty
        </button>
      </div>

      <div className="docket-implication">
        {getImplication(threshold)}
      </div>
    </div>
  );
}
