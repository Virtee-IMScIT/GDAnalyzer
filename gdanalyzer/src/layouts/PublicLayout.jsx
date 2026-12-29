import React from 'react';
import { Outlet, NavLink } from 'react-router-dom';
import { Sparkles, ArrowRight, ShieldCheck } from 'lucide-react';

export default function PublicLayout() {
  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh', backgroundColor: 'var(--main-bg)' }}>
      {/* Public Navbar */}
      <header style={{
        height: '72px',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        backdropFilter: 'blur(10px)',
        borderBottom: '1px solid var(--border-color)',
        position: 'sticky',
        top: 0,
        zIndex: 100,
        display: 'flex',
        alignItems: 'center',
        padding: '0 40px'
      }}>
        <div style={{ width: '100%', maxWidth: '1280px', margin: '0 auto', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <NavLink to="/" style={{ display: 'flex', alignItems: 'center', gap: '12px', textDecoration: 'none' }}>
            <div style={{
              width: '40px',
              height: '40px',
              borderRadius: 'var(--radius-md)',
              background: 'var(--ai-gradient)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'white'
            }}>
              <Sparkles size={22} />
            </div>
            <div>
              <span style={{ fontSize: '18px', fontWeight: 800, color: 'var(--sidebar-bg)' }}>
                GD<span style={{ color: 'var(--primary)' }}>Analyzer</span>
              </span>
            </div>
          </NavLink>

          <nav style={{ display: 'flex', alignItems: 'center', gap: '28px' }}>
            <a href="#overview" style={{ fontSize: '14px', fontWeight: 500, color: 'var(--text-secondary)' }}>Overview</a>
            <a href="#modules" style={{ fontSize: '14px', fontWeight: 500, color: 'var(--text-secondary)' }}>8 AI Modules</a>
            <a href="#how-it-works" style={{ fontSize: '14px', fontWeight: 500, color: 'var(--text-secondary)' }}>How It Works</a>
            <a href="#applications" style={{ fontSize: '14px', fontWeight: 500, color: 'var(--text-secondary)' }}>Applications</a>
          </nav>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <NavLink to="/login" className="btn btn-secondary btn-sm">
              Sign In
            </NavLink>
            <NavLink to="/dashboard" className="btn btn-primary btn-sm">
              <span>Open Dashboard</span>
              <ArrowRight size={14} />
            </NavLink>
          </div>
        </div>
      </header>

      {/* Page Body */}
      <main style={{ flex: 1 }}>
        <Outlet />
      </main>

      {/* Public Footer */}
      <footer style={{
        backgroundColor: 'var(--sidebar-bg)',
        color: '#94A3B8',
        padding: '48px 40px 24px',
        borderTop: '1px solid var(--sidebar-border)'
      }}>
        <div style={{ width: '100%', maxWidth: '1280px', margin: '0 auto', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '30px', paddingBottom: '32px', borderBottom: '1px solid var(--sidebar-border)' }}>
          <div style={{ maxWidth: '380px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px', color: 'white', marginBottom: '12px' }}>
              <div style={{ width: '32px', height: '32px', borderRadius: 'var(--radius-sm)', background: 'var(--ai-gradient)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <Sparkles size={18} />
              </div>
              <span style={{ fontSize: '16px', fontWeight: 700 }}>GDAnalyzer Platform</span>
            </div>
            <p style={{ fontSize: '13px', color: '#64748B', lineHeight: 1.6 }}>
              AI-based group discussion evaluation system analyzing speech fluency, topic relevance, sentiment, and time utilization for interview preparation and recruitment.
            </p>
          </div>

          <div>
            <h4 style={{ color: 'white', fontSize: '14px', marginBottom: '12px' }}>AI Modules</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '13px' }}>
              <span>Speaker Diarization &amp; Time Tracking</span>
              <span>Whisper Speech-to-Text</span>
              <span>Speech Fluency &amp; Filler Analysis</span>
              <span>Sentence-Transformers Relevance</span>
              <span>VADER Sentiment &amp; Tone</span>
              <span>Facial Expression &amp; Gestures</span>
            </div>
          </div>

          <div>
            <h4 style={{ color: 'white', fontSize: '14px', marginBottom: '12px' }}>Platform</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: '13px' }}>
              <NavLink to="/dashboard" style={{ color: '#94A3B8' }}>Dashboard Overview</NavLink>
              <NavLink to="/evaluation/live" style={{ color: '#94A3B8' }}>Live Discussion Monitoring</NavLink>
              <NavLink to="/results/individual" style={{ color: '#94A3B8' }}>Individual Reports</NavLink>
              <NavLink to="/results/comparison" style={{ color: '#94A3B8' }}>Comparison Reports</NavLink>
              <NavLink to="/management/settings" style={{ color: '#94A3B8' }}>Scoring Settings</NavLink>
            </div>
          </div>
        </div>

        <div style={{ width: '100%', maxWidth: '1280px', margin: '24px auto 0', display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '12px', color: '#64748B' }}>
          <span>&copy; {new Date().getFullYear()} GDAnalyzer. Built with React.js, FastAPI, Faster-Whisper, and Sentence Transformers.</span>
          <div style={{ display: 'flex', gap: '16px' }}>
            <span>Privacy &amp; Consent</span>
            <span>Terms of Service</span>
            <span>Ethical AI Disclosure</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
