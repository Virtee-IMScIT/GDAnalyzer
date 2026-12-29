import React from 'react';
import { ArrowUpRight, ArrowDownRight, Minus } from 'lucide-react';

export default function StatCard({ label, value, icon: Icon, color = 'blue', trend, trendText }) {
  const colorClass = `stat-icon-${color}`;

  return (
    <div className="stat-card">
      <div className="stat-card-top">
        <div className={`stat-icon-wrapper ${colorClass}`}>
          {Icon && <Icon size={22} />}
        </div>
        {trend && (
          <div className={`stat-trend ${trend > 0 ? 'positive' : trend < 0 ? 'negative' : 'neutral'}`}>
            {trend > 0 ? <ArrowUpRight size={13} /> : trend < 0 ? <ArrowDownRight size={13} /> : <Minus size={13} />}
            <span>{trendText || `${Math.abs(trend)}%`}</span>
          </div>
        )}
      </div>
      <div className="stat-card-bottom">
        <div className="stat-value">{value}</div>
        <div className="stat-label">{label}</div>
      </div>
    </div>
  );
}
