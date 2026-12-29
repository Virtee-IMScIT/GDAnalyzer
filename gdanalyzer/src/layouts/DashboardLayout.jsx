import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import Header from '../components/Header';

export default function DashboardLayout() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const isMobile = () => window.matchMedia('(max-width: 1024px)').matches;
  const toggle = () => (isMobile() ? setMobileOpen(v => !v) : setCollapsed(v => !v));

  return (
    <div className={`rs-shell ${collapsed ? 'is-collapsed' : ''} ${mobileOpen ? 'is-mobile-open' : ''}`}>
      {mobileOpen && <div className="rs-backdrop" onClick={() => setMobileOpen(false)} />}
      <Sidebar collapsed={collapsed} onNavigate={() => setMobileOpen(false)} />
      <div className="rs-main">
        <Header onToggle={toggle} />
        <main className="rs-content"><Outlet /></main>
        <footer className="rs-footer">
          <span>© {new Date().getFullYear()} GDAnalyzer. All rights reserved.</span>
          <span>Smarter Evaluation &nbsp;•&nbsp; Fairer Assessment &nbsp;•&nbsp; Better Communication</span>
        </footer>
      </div>
    </div>
  );
}
