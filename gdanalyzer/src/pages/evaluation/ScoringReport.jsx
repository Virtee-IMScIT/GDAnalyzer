import React, { useState, useEffect } from 'react';
import SourceBar from '../../components/SourceBar';
import { getActiveTranscript } from '../../services/transcriptSource';
import { NavLink } from 'react-router-dom';
import {
  Award,
  Sliders,
  Sparkles,
  Download,
  FileCheck,
  Activity,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ArrowRight
} from 'lucide-react';
import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  Tooltip
} from 'recharts';
import { evaluationService, reportService } from '../../services/api';

export default function ScoringReport() {
  const [topic, setTopic] = useState('Will AI replace human jobs?');
  const [segments, setSegments] = useState([]);
  const [evalResult, setEvalResult] = useState(null);
  const [loading, setLoading] = useState(true);

  // Weights state
  const [weights, setWeights] = useState({
    relevance: 0.40,
    participation: 0.30,
    structure: 0.20,
    initiative: 0.10,
    speech_quality: 0.00,
    novelty: 0.00
  });

  const runEvaluation = async (currentWeights) => {
    setLoading(true);
    try {
      const sample = await getActiveTranscript();
      setSegments(sample.segments);
      setTopic(sample.topic);

      const res = await evaluationService.runCompleteEvaluation({
        topic: sample.topic,
        segments: sample.segments,
        slot_seconds: 120,
        expected_participants: 3,
        weights: currentWeights,
        is_demo: false
      });
      setEvalResult(res.result);
    } catch (err) {
      console.warn('Scoring evaluation error:', err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runEvaluation(weights);
  }, []);

  const handleWeightChange = (key, val) => {
    const updated = { ...weights, [key]: parseFloat(val) };
    setWeights(updated);
    runEvaluation(updated);
  };

  const scores = evalResult?.scores || {};
  const feedback = evalResult?.feedback || {};
  const speakers = Object.keys(scores);

  // First speaker radar data for visualization
  const firstSpeaker = speakers[0];
  const firstSpeakerScores = scores[firstSpeaker] || {};
  const radarData = [
    { subject: 'Relevance', score: Math.round(firstSpeakerScores.relevance || 0), fullMark: 100 },
    { subject: 'Participation', score: Math.round(firstSpeakerScores.participation || 0), fullMark: 100 },
    { subject: 'Structure', score: Math.round(firstSpeakerScores.structure || 0), fullMark: 100 },
    { subject: 'Initiative', score: Math.round(firstSpeakerScores.initiative || 0), fullMark: 100 },
    { subject: 'Fluency', score: Math.round(firstSpeakerScores.speech_quality || 0), fullMark: 100 },
    { subject: 'Novelty', score: Math.round(firstSpeakerScores.novelty || 0), fullMark: 100 },
  ];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <SourceBar />
      {/* Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #1A284F 100%)', color: 'white' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <div className="badge-ai" style={{ backgroundColor: 'rgba(56, 103, 245, 0.2)', color: '#60A5FA', border: '1px solid rgba(56, 103, 245, 0.3)', marginBottom: '8px' }}>
              Module 8 &middot; Scoring &amp; Feedback Engine
            </div>
            <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Scoring Methodology &amp; Feedback Generation</h2>
            <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
              Transparent, rule-based weighted assessment formula with zero black-box scoring. Every point is backed by concrete transcript evidence.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <NavLink to="/results/individual" className="btn btn-primary btn-sm">
              <FileCheck size={14} />
              <span>View Individual Reports</span>
            </NavLink>
          </div>
        </div>
      </div>

      {/* Interactive Scoring Weights Simulator & Radar */}
      <div className="analytics-grid">
        {/* Radar Chart */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <Award size={18} color="var(--primary)" />
              <span>Multi-Dimensional Competency Radar: {firstSpeaker}</span>
            </div>
            <span className="badge-ai">Score: {firstSpeakerScores.overall || 0} / 100</span>
          </div>

          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer width="100%" height="100%">
              <RadarChart data={radarData} margin={{ top: 10, right: 20, left: 20, bottom: 10 }}>
                <PolarGrid stroke="#E2E8F0" />
                <PolarAngleAxis dataKey="subject" tick={{ fontSize: 12, fill: '#17233D', fontWeight: 600 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} stroke="#94A3B8" />
                <Radar name={firstSpeaker} dataKey="score" stroke="#3867F5" fill="#3867F5" fillOpacity={0.35} />
                <Tooltip />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Weights Adjustment Sliders */}
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <Sliders size={18} color="var(--ai-purple)" />
              <span>Criteria Weight Simulator</span>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '2px' }}>
                <span className="font-semibold">Relevance Weight</span>
                <span className="font-bold text-primary">{Math.round(weights.relevance * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.80"
                step="0.05"
                style={{ width: '100%' }}
                value={weights.relevance}
                onChange={(e) => handleWeightChange('relevance', e.target.value)}
              />
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '2px' }}>
                <span className="font-semibold">Participation Weight</span>
                <span className="font-bold text-primary">{Math.round(weights.participation * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.10"
                max="0.60"
                step="0.05"
                style={{ width: '100%' }}
                value={weights.participation}
                onChange={(e) => handleWeightChange('participation', e.target.value)}
              />
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '2px' }}>
                <span className="font-semibold">Structure &amp; Discourse Markers</span>
                <span className="font-bold text-primary">{Math.round(weights.structure * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.00"
                max="0.40"
                step="0.05"
                style={{ width: '100%' }}
                value={weights.structure}
                onChange={(e) => handleWeightChange('structure', e.target.value)}
              />
            </div>

            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '2px' }}>
                <span className="font-semibold">Initiative (Early Entry)</span>
                <span className="font-bold text-primary">{Math.round(weights.initiative * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.00"
                max="0.30"
                step="0.05"
                style={{ width: '100%' }}
                value={weights.initiative}
                onChange={(e) => handleWeightChange('initiative', e.target.value)}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Overall Participant Scores Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Award size={18} color="var(--primary)" />
            <span>Overall Practice Scores Summary</span>
          </div>
          <span className="badge-ai">Normalized Weighted Aggregation</span>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Participant</th>
                <th>Relevance ({Math.round(weights.relevance * 100)}%)</th>
                <th>Participation ({Math.round(weights.participation * 100)}%)</th>
                <th>Structure ({Math.round(weights.structure * 100)}%)</th>
                <th>Initiative ({Math.round(weights.initiative * 100)}%)</th>
                <th style={{ textAlign: 'right' }}>Overall Score</th>
              </tr>
            </thead>
            <tbody>
              {speakers.map((spk, idx) => {
                const sc = scores[spk] || {};
                return (
                  <tr key={idx}>
                    <td style={{ fontWeight: 700, color: 'var(--primary)' }}>{spk}</td>
                    <td>{sc.relevance !== null ? `${Math.round(sc.relevance)} pts` : 'N/A'}</td>
                    <td>{sc.participation !== null ? `${Math.round(sc.participation)} pts` : 'N/A'}</td>
                    <td>{sc.structure !== null ? `${Math.round(sc.structure)} pts` : 'N/A'}</td>
                    <td>{sc.initiative !== null ? `${Math.round(sc.initiative)} pts` : 'N/A'}</td>
                    <td style={{ textAlign: 'right' }}>
                      <span className="score-badge-circle" style={{ marginLeft: 'auto' }}>
                        {sc.overall !== null ? Math.round(sc.overall) : '--'}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Evidence-Linked Feedback List */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <CheckCircle2 size={18} color="var(--success)" />
            <span>Evidence-Linked Actionable Feedback</span>
          </div>
        </div>

        <div className="feedback-list">
          {speakers.map((spk) => {
            const items = feedback[spk] || [];
            return (
              <div key={spk} style={{ marginBottom: '16px' }}>
                <h4 style={{ fontSize: '15px', color: 'var(--primary)', marginBottom: '8px' }}>{spk}:</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                  {items.map((it, idx) => (
                    <div key={idx} className={`feedback-card ${it.type}`}>
                      <div className="feedback-content">
                        <span className="feedback-message">{it.message}</span>
                        <span className="feedback-evidence">Evidence: {it.evidence}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
