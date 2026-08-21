import React from 'react';

export default function Logo({ collapsed = false, showTagline = true }) {
  return (
    <div className={`rail-logo ${collapsed ? 'collapsed' : ''}`}>
      <div className="rail-logo-mark">
        <svg width="28" height="28" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
          {/* Outer graph topology nodes */}
          <circle cx="16" cy="4" r="2.5" fill="#E1DDD4" opacity="0.6" />
          <circle cx="27" cy="11" r="2.5" fill="#E1DDD4" opacity="0.6" />
          <circle cx="27" cy="23" r="2.5" fill="#E1DDD4" opacity="0.6" />
          <circle cx="16" cy="28" r="2.5" fill="#E1DDD4" opacity="0.6" />
          <circle cx="5" cy="23" r="2.5" fill="#E1DDD4" opacity="0.6" />
          <circle cx="5" cy="11" r="2.5" fill="#E1DDD4" opacity="0.6" />
          
          {/* Interlocking aperture structure lines */}
          <path d="M16 4L27 11M27 11L27 23M27 23L16 28M16 28L5 23M5 23L5 11M5 11L16 4" stroke="#4E9A84" strokeWidth="1" opacity="0.4" />
          <path d="M16 4L27 23M27 11L5 23M16 28L5 11" stroke="#E1DDD4" strokeWidth="0.75" strokeDasharray="2 2" opacity="0.3" />

          {/* Central aperture iris */}
          <circle cx="16" cy="16" r="6.5" fill="#173046" stroke="#E9AE3A" strokeWidth="1.5" />
          
          {/* Central saffron eye */}
          <circle cx="16" cy="16" r="3" fill="#E9AE3A" />
          <circle cx="16" cy="16" r="1.2" fill="#173046" />
        </svg>
        {!collapsed && <span className="rail-logo-wordmark">ARGUS</span>}
      </div>
      {!collapsed && showTagline && (
        <div className="rail-logo-tagline">
          Abuse-Ring Graph-based User Sentinel
        </div>
      )}
    </div>
  );
}
