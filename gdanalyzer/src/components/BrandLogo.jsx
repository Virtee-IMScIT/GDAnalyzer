import React from 'react';

/** GDAnalyzer brand mark: gradient brain/circuit glyph + wordmark. */
export function BrainMark({ size = 40 }) {
  const id = React.useId().replace(/:/g, '');
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" fill="none" aria-hidden="true">
      <defs>
        <linearGradient id={`g${id}`} x1="6" y1="6" x2="42" y2="42" gradientUnits="userSpaceOnUse">
          <stop stopColor="#2F7BFF" /><stop offset="1" stopColor="#9B5CF6" />
        </linearGradient>
      </defs>
      <g stroke={`url(#g${id})`} strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round">
        <path d="M24 7v34" />
        <path d="M24 10c-4-4-11-2-12 3-4 1-6 6-3 9-2 4 1 9 5 9 1 4 7 5 10 1" />
        <path d="M24 10c4-4 11-2 12 3 4 1 6 6 3 9 2 4-1 9-5 9-1 4-7 5-10 1" />
        <path d="M24 19h-6M24 26h-7M24 33h-4M24 19h6M24 26h7M24 33h4" />
      </g>
      <g fill={`url(#g${id})`}><circle cx="17" cy="19" r="2" /><circle cx="16" cy="26" r="2" /><circle cx="31" cy="19" r="2" /><circle cx="32" cy="26" r="2" /></g>
    </svg>
  );
}

export default function BrandLogo({ size = 40, tone = 'dark', subtitle = 'AI Powered Group Discussion Evaluation' }) {
  return (
    <span className={`rs-brand rs-brand--${tone}`}>
      <BrainMark size={size} />
      <span className="rs-brand-text">
        <span className="rs-brand-name">GDAnalyzer</span>
        {subtitle && <span className="rs-brand-sub">{subtitle}</span>}
      </span>
    </span>
  );
}
