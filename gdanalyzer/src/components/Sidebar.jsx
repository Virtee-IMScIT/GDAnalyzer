import React, { useEffect, useState } from 'react';
import { NavLink, useLocation } from 'react-router-dom';
import {
  Home, CalendarDays, PlusCircle, Sparkles, BarChart3, Users, History, Settings,
  ChevronDown, Radio, Mic, FileText, Volume2, MessageSquare, Smile, ScanFace, Hand, Trophy,
  User, GitCompare, Download, UserSquare2, FileBarChart
} from 'lucide-react';
import BrandLogo from './BrandLogo';

const GROUPS = [
  { key: 'evaluation', label: 'Evaluation', icon: Sparkles, base: '/evaluation', items: [
    { to: '/evaluation/live', label: 'Live Monitoring', icon: Radio },
    { to: '/evaluation/speakers', label: 'Speaker Tracking', icon: Users },
    { to: '/evaluation/speech-to-text', label: 'Speech-to-Text', icon: Mic },
    { to: '/evaluation/speech-quality', label: 'Speech Quality', icon: Volume2 },
    { to: '/evaluation/content-analysis', label: 'Content Analysis', icon: FileText },
    { to: '/evaluation/sentiment', label: 'Sentiment Analysis', icon: Smile },
    { to: '/evaluation/facial-expression', label: 'Facial Analysis', icon: ScanFace },
    { to: '/evaluation/gesture-detection', label: 'Gesture Analysis', icon: Hand },
    { to: '/evaluation/scoring', label: 'Scoring & Report', icon: Trophy },
  ]},
  { key: 'results', label: 'Results', icon: BarChart3, base: '/results', items: [
    { to: '/results/individual', label: 'Individual Reports', icon: FileBarChart },
    { to: '/results/comparison', label: 'Comparison Reports', icon: GitCompare },
    { to: '/results/export', label: 'Export Reports', icon: Download },
  ]},
  { key: 'management', label: 'Management', icon: UserSquare2, base: '/management', items: [
    { to: '/management/participants', label: 'Participants', icon: Users },
    { to: '/management/history', label: 'Session History', icon: History },
    { to: '/management/settings', label: 'Settings', icon: Settings },
    { to: '/management/profile', label: 'Profile', icon: User },
  ]},
];

const TOP = [
  { to: '/dashboard', label: 'Dashboard', icon: Home },
  { to: '/sessions', label: 'GD Sessions', icon: CalendarDays, end: true },
  { to: '/sessions/create', label: 'Create Session', icon: PlusCircle },
];

export default function Sidebar({ collapsed, onNavigate }) {
  const { pathname } = useLocation();
  const [open, setOpen] = useState(() => new Set(GROUPS.filter(g => pathname.startsWith(g.base)).map(g => g.key)));

  // Keep the group containing the current page expanded.
  useEffect(() => {
    const g = GROUPS.find(x => pathname.startsWith(x.base));
    if (g) setOpen(prev => (prev.has(g.key) ? prev : new Set(prev).add(g.key)));
  }, [pathname]);

  const toggle = (key) => setOpen(prev => {
    const next = new Set(prev); next.has(key) ? next.delete(key) : next.add(key); return next;
  });

  return (
    <aside className={`rs-sidebar ${collapsed ? 'is-collapsed' : ''}`} aria-label="Primary navigation">
      <NavLink to="/dashboard" className="rs-sidebar-brand" onClick={onNavigate}>
        <BrandLogo size={collapsed ? 34 : 40} tone="light" subtitle={collapsed ? null : 'AI Powered Group Discussion Evaluation'} />
      </NavLink>

      <nav className="rs-nav">
        {TOP.map(({ to, label, icon: Icon, end }) => (
          <NavLink key={to} to={to} end={end} onClick={onNavigate} title={label}
                   className={({ isActive }) => `rs-nav-item ${isActive ? 'is-active' : ''}`}>
            <Icon size={20} /><span className="rs-label">{label}</span>
          </NavLink>
        ))}
        <div className="rs-nav-divider" />

        {GROUPS.map(({ key, label, icon: Icon, base, items }) => {
          const isOpen = open.has(key);
          const groupActive = pathname.startsWith(base);
          return (
            <div key={key} className="rs-group">
              <button type="button" aria-expanded={isOpen} title={label}
                      className={`rs-nav-item rs-group-btn ${groupActive ? 'is-active' : ''}`}
                      onClick={() => toggle(key)}>
                <Icon size={20} /><span className="rs-label">{label}</span>
                <ChevronDown size={16} className={`rs-chevron ${isOpen ? 'is-open' : ''}`} />
              </button>
              {isOpen && !collapsed && (
                <div className="rs-sub">
                  {items.map(({ to, label: l, icon: SubIcon }) => (
                    <NavLink key={to} to={to} onClick={onNavigate}
                             className={({ isActive }) => `rs-sub-item ${isActive ? 'is-active' : ''}`}>
                      <SubIcon size={15} /><span>{l}</span>
                    </NavLink>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </nav>

      {!collapsed && (
        <div className="rs-promo">
          <div className="rs-promo-title">Let AI do the heavy analysis</div>
          <p>Accurate, unbiased and detailed evaluation across all 8 AI modules.</p>
          <NavLink to="/evaluation/scoring" className="rs-promo-btn" onClick={onNavigate}>Explore Features →</NavLink>
        </div>
      )}
      <svg className="rs-wave" viewBox="0 0 240 70" preserveAspectRatio="none" aria-hidden="true">
        <path d="M0 40 C40 10 80 60 120 36 S200 8 240 34 V70 H0Z" fill="rgba(59,107,255,.28)" />
        <path d="M0 52 C50 30 90 70 140 48 S210 30 240 50 V70 H0Z" fill="rgba(110,86,255,.30)" />
      </svg>
    </aside>
  );
}
