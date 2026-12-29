import React, { useState, useEffect } from 'react';
import SourceBar from '../../components/SourceBar';
import { getActiveTranscript } from '../../services/transcriptSource';
import {
  Volume2,
  Clock,
  Sparkles,
  BarChart2,
  TrendingUp,
  AlertCircle,
  HelpCircle
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend
} from 'recharts';
import { evaluationService } from '../../services/api';

export default function SpeechQualityAnalysis() {
  const [segments, setSegments] = useState([]);
  const [qualityData, setQualityData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadSpeechQuality() {
      try {
        const sample = await getActiveTranscript();
        setSegments(sample.segments);
        const data = await evaluationService.evaluateSpeechQuality(sample.segments);
        setQualityData(data);
      } catch (err) {
        console.warn('Speech quality error:', err.message);
      } finally {
        setLoading(false);
      }
    }
    loadSpeechQuality();
  }, []);

  const speakersList = qualityData?.speakers ? Object.entries(qualityData.speakers) : [];

  // Chart data for WPM and Fluency comparison
  const chartData = speakersList.map(([spk, stats]) => ({
    name: spk,
    WPM: Math.round(stats.wpm || 0),
    Fluency: Math.round(stats.fluency?.score || 0),
    Fillers: stats.fillers?.count || 0
  }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <SourceBar />
      {/* Header Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #1A284F 100%)', color: 'white' }}>
        <div>
          <div className="badge-ai" style={{ backgroundColor: 'rgba(22, 163, 106, 0.2)', color: '#34D399', border: '1px solid rgba(22, 163, 106, 0.3)', marginBottom: '8px' }}>
            Module 3 &middot; Speech Quality &amp; Fluency
          </div>
          <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Speech Quality &amp; Fluency Analysis</h2>
          <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
            Measures speaking pace (Words Per Minute), filler words rate, and silent pause intervals to calculate the 0–100 Fluency Index.
          </p>
        </div>
      </div>

      {/* Comparative WPM and Fluency Charts */}
      <div className="analytics-grid">
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <BarChart2 size={18} color="var(--primary)" />
              <span>Speaking Pace &amp; Fluency Comparison</span>
            </div>
          </div>
          <div style={{ width: '100%', height: 260 }}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#78849B' }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fontSize: 12, fill: '#78849B' }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="WPM" fill="#3867F5" radius={[4, 4, 0, 0]} />
                <Bar dataKey="Fluency" fill="#16A36A" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Informational Guidance Box */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px', fontSize: '15px', fontWeight: 700, color: 'var(--text-primary)' }}>
              <HelpCircle size={18} color="var(--primary)" />
              <span>Transparent Measurement Criteria</span>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '10px', fontSize: '13px', color: 'var(--text-secondary)' }}>
              <div>
                <strong style={{ color: 'var(--text-primary)' }}>Pace:</strong> Words per minute compared with a configured reference range. It is descriptive, not a quality judgement, and is only an estimate unless timestamps come from audio.
              </div>
              <div>
                <strong style={{ color: 'var(--text-primary)' }}>Filler Words:</strong> Detects hesitation words like "um", "uh", or contextual "like" when set off by commas.
              </div>
              <div>
                <strong style={{ color: 'var(--text-primary)' }}>Fluency Formula:</strong> Weighted combination of low disfluencies: Fillers (50%), Pause Share (30%), Long Pauses (20%).
              </div>
            </div>
          </div>

          <div style={{ padding: '10px 14px', borderRadius: 'var(--radius-md)', backgroundColor: 'var(--card-bg-subtle)', border: '1px solid var(--border-color)', fontSize: '12px', color: 'var(--text-muted)' }}>
            Note: Speech quality reflects verbal fluency patterns and does not evaluate intelligence or personality.
          </div>
        </div>
      </div>

      {/* Participant-wise Deep Dive Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Volume2 size={18} color="var(--primary)" />
            <span>Participant Speech Quality Breakdown</span>
          </div>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th>Participant</th>
                <th>Words</th>
                <th>Speaking Duration</th>
                <th>Pace (WPM)</th>
                <th>Pace Description</th>
                <th>Filler Count</th>
                <th>Fillers / 100 W</th>
                <th style={{ textAlign: 'right' }}>Fluency Score</th>
              </tr>
            </thead>
            <tbody>
              {speakersList.map(([spk, s], idx) => {
                const fluency = s.fluency?.score;
                return (
                  <tr key={idx}>
                    <td style={{ fontWeight: 700, color: 'var(--primary)' }}>{spk}</td>
                    <td>{s.words}</td>
                    <td>{s.speaking_seconds ? `${Math.round(s.speaking_seconds)}s` : 'Estimated'}</td>
                    <td style={{ fontWeight: 600 }}>{s.wpm ? Math.round(s.wpm) : 'N/A'}</td>
                    <td>
                      <span className="status-badge active" style={{ fontSize: '11.5px' }}>
                        {s.pace || 'unavailable'}
                      </span>
                    </td>
                    <td>{s.fillers?.count || 0}</td>
                    <td>{typeof s.fillers?.per_100_words === 'number' ? s.fillers.per_100_words.toFixed(1) : '—'}</td>
                    <td style={{ textAlign: 'right' }}>
                      <span style={{ fontWeight: 800, fontSize: '15px', color: fluency > 80 ? 'var(--success)' : 'var(--primary)' }}>
                        {fluency !== null && fluency !== undefined ? `${fluency} / 100` : 'N/A'}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
