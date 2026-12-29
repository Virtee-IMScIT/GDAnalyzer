import React from 'react';
import { Outlet, NavLink } from 'react-router-dom';
import { Mic, Brain, ScanFace, PersonStanding, BarChart3, FileText } from 'lucide-react';
import BrandLogo from '../components/BrandLogo';

const FEATS = [
  [Mic, 'Speech Analysis', 'Transcription & fluency analysis'],
  [Brain, 'Sentiment Analysis', 'Detect emotions & tone'],
  [ScanFace, 'Facial Recognition', 'Identify expressions & confidence'],
  [PersonStanding, 'Gesture Detection', 'Track body language & eye contact'],
  [BarChart3, 'AI Scoring', 'Fair & objective evaluation'],
  [FileText, 'Detailed Reports', 'Individual & comparative insights'],
];

export default function AuthLayout() {
  return (
    <div className="ra">
      <div className="ra-top">
        <NavLink to="/" style={{ textDecoration: 'none' }}><BrandLogo tone="dark" /></NavLink>
        <span>Smarter Evaluation &nbsp;•&nbsp; Fairer Assessment &nbsp;•&nbsp; Better Communication</span>
      </div>
      <div className="ra-body">
        <section className="ra-hero" aria-label="About GDAnalyzer">
          <h1>Welcome Back to <em>GDAnalyzer</em></h1>
          <h2>AI-Powered Group Discussion Evaluation System</h2>
          <p>Analyze, evaluate and get detailed insights on participant performance using advanced AI, speech, facial and gesture recognition.</p>
          <div className="ra-feats">
            {FEATS.map(([I, t, d]) => (
              <div key={t} className="ra-feat"><span className="rs-tile"><I size={18} /></span><div><strong>{t}</strong><small>{d}</small></div></div>
            ))}
          </div>
          <img src="/assets/login-hero.jpg" alt="Participants in a group discussion with AI analysis overlays" />
        </section>
        <section className="ra-form"><div className="ra-card"><BrandLogo tone="dark" /><Outlet /></div></section>
      </div>
      <div className="ra-bottom"><span>© {new Date().getFullYear()} GDAnalyzer. All rights reserved.</span><span>Built for better communication</span></div>
    </div>
  );
}
