import React, { useState, useEffect } from 'react';
import SourceBar from '../../components/SourceBar';
import { getActiveTranscript } from '../../services/transcriptSource';
import {
  Activity,
  Sliders,
  Sparkles,
  BookOpen,
  Repeat,
  CheckCircle2,
  AlertTriangle,
  HelpCircle
} from 'lucide-react';
import { evaluationService } from '../../services/api';

export default function ContentAnalysis() {
  const [topic, setTopic] = useState('Will AI replace human jobs?');
  const [segments, setSegments] = useState([]);
  const [contentData, setContentData] = useState(null);
  const [relThresh, setRelThresh] = useState(0.45);
  const [bordThresh, setBordThresh] = useState(0.30);
  const [loading, setLoading] = useState(true);

  const loadContent = async (customTopic, customSegments, rThresh, bThresh) => {
    setLoading(true);
    try {
      const data = await evaluationService.evaluateContent(customTopic, customSegments, rThresh, bThresh);
      setContentData(data);
    } catch (err) {
      console.warn('Content analysis error:', err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    async function init() {
      try {
        const sample = await getActiveTranscript();
        setTopic(sample.topic);
        setSegments(sample.segments);
        loadContent(sample.topic, sample.segments, 0.45, 0.30);
      } catch (err) {
        console.warn('Error loading sample transcript:', err.message);
      }
    }
    init();
  }, []);

  const handleReanalyze = () => {
    loadContent(topic, segments, relThresh, bordThresh);
  };

  const getLabelBadge = (label) => {
    if (label === 'Relevant') return <span className="status-badge completed">Relevant</span>;
    if (label === 'Borderline') return <span className="status-badge scheduled">Borderline</span>;
    if (label === 'Off-topic') return <span className="status-badge danger">Off-topic</span>;
    return <span className="status-badge draft">Too short</span>;
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <SourceBar />
      {/* Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #1A284F 100%)', color: 'white' }}>
        <div>
          <div className="badge-ai" style={{ backgroundColor: 'rgba(135, 85, 232, 0.2)', color: '#C084FC', border: '1px solid rgba(135, 85, 232, 0.3)', marginBottom: '8px' }}>
            Module 4 &middot; NLP Semantic Analysis
          </div>
          <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Discussion Content &amp; Topic Relevance</h2>
          <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
            Uses Sentence-Transformers embeddings (all-MiniLM-L6-v2) to calculate cosine similarity between each participant's turn and the discussion topic.
          </p>
        </div>
      </div>

      {/* Thresholds and Topic Controls */}
      <div className="card">
        <div style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '24px', alignItems: 'center' }}>
          <div>
            <label className="form-label">Discussion Prompt / Topic Vector Target</label>
            <div style={{ display: 'flex', gap: '10px' }}>
              <input
                type="text"
                className="form-control"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
              />
              <button className="btn btn-primary" onClick={handleReanalyze} disabled={loading}>
                Re-Embed
              </button>
            </div>
            <span className="form-helper">Model: {contentData?.embedder || 'Sentence Transformers all-MiniLM-L6-v2'}</span>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px', padding: '14px', backgroundColor: 'var(--card-bg-subtle)', borderRadius: 'var(--radius-md)' }}>
            <div>
              <label style={{ fontSize: '12px', fontWeight: 600 }}>Relevant ({relThresh})</label>
              <input
                type="range"
                min="0.30"
                max="0.75"
                step="0.05"
                style={{ width: '100%' }}
                value={relThresh}
                onChange={(e) => setRelThresh(parseFloat(e.target.value))}
              />
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>&ge; {relThresh} is Relevant</span>
            </div>
            <div>
              <label style={{ fontSize: '12px', fontWeight: 600 }}>Borderline ({bordThresh})</label>
              <input
                type="range"
                min="0.10"
                max="0.45"
                step="0.05"
                style={{ width: '100%' }}
                value={bordThresh}
                onChange={(e) => setBordThresh(parseFloat(e.target.value))}
              />
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>&lt; {bordThresh} is Off-Topic</span>
            </div>
          </div>
        </div>
      </div>

      {/* Vocabulary Diversity & Contribution Novelty Summaries */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '20px' }}>
        {contentData?.speaker_summaries && Object.entries(contentData.speaker_summaries).map(([spk, summary], idx) => {
          const vocab = summary.vocabulary || {};
          const nov = summary.novelty || {};
          return (
            <div key={idx} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <h3 style={{ fontSize: '16px', fontWeight: 700, color: 'var(--primary)' }}>{spk}</h3>
                <span className="badge-ai">{summary.turn_count} Turns</span>
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Vocabulary Diversity (TTR)</span>
                  <span className="font-bold">{vocab.diversity_pct ? `${vocab.diversity_pct}%` : 'N/A'}</span>
                </div>
                <div className="progress-bar-wrapper">
                  <div className="progress-bar-fill purple" style={{ width: `${vocab.diversity_pct || 0}%` }}></div>
                </div>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {vocab.unique_words || 0} unique out of {vocab.total_words || 0} words
                </span>
              </div>

              <div style={{ borderTop: '1px solid var(--border-light)', paddingTop: '10px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>Novelty Indicator</span>
                  <span className="font-bold text-success">{nov.novelty_share_pct ? `${nov.novelty_share_pct}%` : '100%'}</span>
                </div>
                <div className="progress-bar-wrapper">
                  <div className="progress-bar-fill success" style={{ width: `${nov.novelty_share_pct || 100}%` }}></div>
                </div>
                <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                  {nov.judged_turns || 0} turns evaluated for distinct ideas
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Turn-by-Turn Semantic Cosine Similarity Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Activity size={18} color="var(--primary)" />
            <span>Turn-by-Turn Semantic Embedding Scores</span>
          </div>
          <span className="badge-ai">Cosine Metric against Topic</span>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '80px' }}>Turn #</th>
                <th style={{ width: '140px' }}>Speaker</th>
                <th>Utterance Excerpt</th>
                <th style={{ width: '130px' }}>Similarity Score</th>
                <th style={{ width: '120px' }}>Classification</th>
                <th style={{ width: '100px', textAlign: 'right' }}>Points</th>
              </tr>
            </thead>
            <tbody>
              {contentData?.turns_analysis?.map((r, idx) => (
                <tr key={idx}>
                  <td style={{ color: 'var(--text-muted)', fontWeight: 600 }}>#{r.turn_index + 1}</td>
                  <td>
                    <span style={{ fontWeight: 700, color: 'var(--primary)' }}>{r.speaker}</span>
                  </td>
                  <td style={{ lineHeight: 1.4, fontSize: '13px' }}>{r.text}</td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                    {typeof r.similarity_score === 'number' ? r.similarity_score.toFixed(3) : 'N/A'}
                  </td>
                  <td>{getLabelBadge(r.label)}</td>
                  <td style={{ textAlign: 'right', fontWeight: 700 }}>
                    {r.points !== null ? `${Math.round(r.points)} pts` : '--'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
