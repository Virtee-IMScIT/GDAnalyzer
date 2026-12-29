import React from 'react';

export default function StatusBadge({ status, label }) {
  const normalized = (status || '').toLowerCase();
  
  let badgeClass = 'draft';
  if (normalized === 'completed' || normalized === 'relevant' || normalized === 'available' || normalized === 'positive') {
    badgeClass = 'completed';
  } else if (normalized === 'active' || normalized === 'live' || normalized === 'processing') {
    badgeClass = 'active';
  } else if (normalized === 'scheduled' || normalized === 'borderline' || normalized === 'warning') {
    badgeClass = 'scheduled';
  } else if (normalized === 'experimental' || normalized === 'optional') {
    badgeClass = 'experimental';
  } else if (normalized === 'off-topic' || normalized === 'negative' || normalized === 'unavailable' || normalized === 'failed') {
    badgeClass = 'danger';
  }

  return (
    <span className={`status-badge ${badgeClass}`}>
      {label || status}
    </span>
  );
}
