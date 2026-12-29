import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Sparkles,
  ArrowRight,
  Mic,
  Activity,
  Smile,
  Eye,
  Hand,
  Award,
  Users,
  CheckCircle2,
  Clock,
  Volume2,
  BarChart3,
  ShieldCheck,
  Building,
  GraduationCap
} from 'lucide-react';

export default function LandingPage() {
  const modules = [
    {
      num: '01',
      title: 'Speaker ID & Time Tracking',
      desc: 'Speaker diarization and turn-taking measurement. Accurately measures seconds utilized against allotted 2-minute speaking slots.',
      tech: 'Diarization & VAD math',
      icon: Users,
      color: 'blue'
    },
    {
      num: '02',
      title: 'Speech-to-Text Transcription',
      desc: 'Converts multi-speaker group audio into timestamped speech segments with human-in-the-loop speaker label editing.',
      tech: 'Faster-Whisper (OpenAI)',
      icon: Mic,
      color: 'purple'
    },
    {
      num: '03',
      title: 'Speech Quality Analysis',
      desc: 'Descriptive words-per-minute pace tracking, filler word detection (always vs comma set-off), pause intervals, and a 0–100 Fluency Index.',
      tech: 'Signal metrics & regex heuristics',
      icon: Volume2,
      color: 'emerald'
    },
    {
      num: '04',
      title: 'Content & Semantic Relevance',
      desc: 'Compares participant arguments to the discussion topic using cosine similarity of sentence embeddings, plus vocabulary diversity (TTR) and novelty.',
      tech: 'Sentence Transformers (all-MiniLM-L6-v2)',
      icon: Activity,
      color: 'amber'
    },
    {
      num: '05',
      title: 'Sentiment & Tone Analysis',
      desc: 'Computes objective positive, negative, and neutral sentence distributions across speaking turns without subjective emotional speculation.',
      tech: 'VADER Sentiment Polarity',
      icon: Smile,
      color: 'purple'
    },
    {
      num: '06',
      title: 'Facial Expression Recognition',
      desc: 'Measures face visibility ratio and camera-facing percentages across sampled video frames, with optional DeepFace emotion indicators.',
      tech: 'OpenCV HaarCascades & DeepFace',
      icon: Eye,
      color: 'blue'
    },
    {
      num: '07',
      title: 'Gesture & Body Language',
      desc: 'Monitors vertical head movement frequency, hand gestures, and posture visibility/stability across sampled discussion frames.',
      tech: 'MediaPipe Task Landmarkers',
      icon: Hand,
      color: 'amber'
    },
    {
      num: '08',
      title: 'Scoring & Report Generation',
      desc: 'Transparent rule-based scoring (Relevance 40%, Participation 30%, Structure 20%, Initiative 10%) with evidence-linked feedback and PDF/CSV exports.',
      tech: 'Configurable weighted formula',
      icon: Award,
      color: 'emerald'
    }
  ];

  return (
    <div>
      {/* Hero Section */}
      <section style={{
        background: 'linear-gradient(180deg, rgba(235, 240, 254, 0.6) 0%, rgba(245, 247, 252, 1) 100%)',
        padding: '80px 24px 60px',
        textAlign: 'center',
        position: 'relative'
      }}>
        <div style={{ maxWidth: '960px', margin: '0 auto' }}>
          <div className="badge-ai" style={{ marginBottom: '20px', padding: '6px 14px', fontSize: '13px' }}>
            <Sparkles size={16} />
            <span>AI-Based Group Discussion Evaluation System</span>
          </div>

          <h1 style={{ fontSize: '3.25rem', fontWeight: 900, letterSpacing: '-0.03em', lineHeight: 1.15, marginBottom: '24px', color: 'var(--sidebar-bg)' }}>
            Elevate Group Discussions with <br />
            <span style={{
              background: 'linear-gradient(135deg, #3867F5 0%, #8755E8 100%)',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent'
            }}>
              Automated, Objective AI Evaluation
            </span>
          </h1>

          <p style={{ fontSize: '1.2rem', color: 'var(--text-secondary)', maxWidth: '720px', margin: '0 auto 36px', lineHeight: 1.6 }}>
            Eliminate human evaluation bias and subjectivity in recruitment and campus placements. Monitor speaking time, speech fluency, semantic topic relevance, and behavioral signals in real time.
          </p>

          <div style={{ display: 'flex', justifyContent: 'center', gap: '16px', flexWrap: 'wrap' }}>
            <NavLink to="/dashboard" className="btn btn-primary btn-lg" style={{ padding: '14px 28px', fontSize: '16px' }}>
              <span>Launch Evaluator Dashboard</span>
              <ArrowRight size={18} />
            </NavLink>
            <NavLink to="/evaluation/live" className="btn btn-secondary btn-lg" style={{ padding: '14px 28px', fontSize: '16px' }}>
              <span>Live Monitoring Cockpit</span>
            </NavLink>
          </div>
        </div>
      </section>

      {/* 8 AI Modules Showcase */}
      <section id="modules" style={{ padding: '80px 24px', maxWidth: '1280px', margin: '0 auto' }}>
        <div style={{ textAlign: 'center', marginBottom: '50px' }}>
          <div className="badge-ai" style={{ marginBottom: '12px' }}>Comprehensive Multi-Modal Architecture</div>
          <h2 style={{ fontSize: '2.25rem', fontWeight: 800 }}>Eight Dedicated AI Evaluation Modules</h2>
          <p style={{ maxWidth: '640px', margin: '8px auto 0' }}>
            Each module implements transparent algorithms with mathematically grounded formulas and verifiable evidence citations.
          </p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '24px' }}>
          {modules.map((m, idx) => {
            const Icon = m.icon;
            return (
              <div key={idx} className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
                    <div className={`stat-icon-wrapper stat-icon-${m.color}`}>
                      <Icon size={22} />
                    </div>
                    <span style={{ fontSize: '12px', fontWeight: 800, color: 'var(--text-muted)' }}>MODULE {m.num}</span>
                  </div>
                  <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: '8px' }}>{m.title}</h3>
                  <p style={{ fontSize: '13.5px', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '16px' }}>{m.desc}</p>
                </div>
                <div style={{ paddingTop: '12px', borderTop: '1px solid var(--border-light)', fontSize: '12px', color: 'var(--primary)', fontWeight: 600 }}>
                  {m.tech}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" style={{ backgroundColor: 'white', padding: '80px 24px', borderTop: '1px solid var(--border-color)', borderBottom: '1px solid var(--border-color)' }}>
        <div style={{ maxWidth: '1100px', margin: '0 auto' }}>
          <div style={{ textAlign: 'center', marginBottom: '50px' }}>
            <h2 style={{ fontSize: '2.25rem', fontWeight: 800 }}>How GDAnalyzer Works</h2>
            <p>From audio recording or live session to verified evidence-backed feedback reports.</p>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '28px' }}>
            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
              <div style={{ width: '56px', height: '56px', borderRadius: 'var(--radius-full)', background: 'var(--primary-light)', color: 'var(--primary)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: '20px' }}>
                1
              </div>
              <h3 style={{ fontSize: '17px', fontWeight: 700 }}>Record or Ingest</h3>
              <p style={{ fontSize: '14px' }}>Upload GD audio/video or launch a live discussion with camera and microphone access.</p>
            </div>

            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
              <div style={{ width: '56px', height: '56px', borderRadius: 'var(--radius-full)', background: 'var(--ai-purple-light)', color: 'var(--ai-purple)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: '20px' }}>
                2
              </div>
              <h3 style={{ fontSize: '17px', fontWeight: 700 }}>Label &amp; Merge Turns</h3>
              <p style={{ fontSize: '14px' }}>Faster-Whisper transcribes speech; speakers are attributed to participants and merged into speaking turns.</p>
            </div>

            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
              <div style={{ width: '56px', height: '56px', borderRadius: 'var(--radius-full)', background: 'var(--success-bg)', color: 'var(--success)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: '20px' }}>
                3
              </div>
              <h3 style={{ fontSize: '17px', fontWeight: 700 }}>Multi-Model AI Scoring</h3>
              <p style={{ fontSize: '14px' }}>NLP sentence transformers compute topic similarity, VADER measures tone, and rule-based weights calculate scores.</p>
            </div>

            <div style={{ textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '14px' }}>
              <div style={{ width: '56px', height: '56px', borderRadius: 'var(--radius-full)', background: 'var(--warning-bg)', color: 'var(--warning)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: '20px' }}>
                4
              </div>
              <h3 style={{ fontSize: '17px', fontWeight: 700 }}>Export &amp; Feedback</h3>
              <p style={{ fontSize: '14px' }}>Export individual and comparison reports as formatted PDFs and CSVs with actionable feedback.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Applications & Use Cases */}
      <section id="applications" style={{ padding: '80px 24px', maxWidth: '1280px', margin: '0 auto' }}>
        <div style={{ textAlign: 'center', marginBottom: '40px' }}>
          <h2 style={{ fontSize: '2.25rem', fontWeight: 800 }}>Real-World Applications</h2>
          <p>Designed for academic institutes, HR recruiters, and candidate practice.</p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '20px' }}>
          <div className="card">
            <GraduationCap size={28} color="var(--primary)" style={{ marginBottom: '12px' }} />
            <h3 style={{ fontSize: '17px', fontWeight: 700, marginBottom: '6px' }}>Campus Placement Drives</h3>
            <p style={{ fontSize: '14px' }}>Fairly evaluate hundreds of students simultaneously across standardized 2-minute speaking slots with zero panelist fatigue.</p>
          </div>

          <div className="card">
            <Building size={28} color="var(--ai-purple)" style={{ marginBottom: '12px' }} />
            <h3 style={{ fontSize: '17px', fontWeight: 700, marginBottom: '6px' }}>Corporate Talent Hiring</h3>
            <p style={{ fontSize: '14px' }}>Benchmark candidates objectively on reasoning structure, peer participation balance, and verbal tone regulation.</p>
          </div>

          <div className="card">
            <Users size={28} color="var(--success)" style={{ marginBottom: '12px' }} />
            <h3 style={{ fontSize: '17px', fontWeight: 700, marginBottom: '6px' }}>Soft-Skill Training</h3>
            <p style={{ fontSize: '14px' }}>Provide participants with clear metrics on filler words, speaking pace (WPM), and concrete evidence of constructive arguments.</p>
          </div>

          <div className="card">
            <ShieldCheck size={28} color="var(--warning)" style={{ marginBottom: '12px' }} />
            <h3 style={{ fontSize: '17px', fontWeight: 700, marginBottom: '6px' }}>Self-Practice Lab</h3>
            <p style={{ fontSize: '14px' }}>Students practice discussing topics with automated timer pacing, immediate relevance scores, and PDF summary progress tracking.</p>
          </div>
        </div>
      </section>
    </div>
  );
}
