import React, { useState, useEffect } from 'react';
import SourceBar from '../../components/SourceBar';
import { getActiveTranscript } from '../../services/transcriptSource';
import {
  Smile,
  Activity,
  BarChart3,
  Sparkles,
  Info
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

export default function SentimentAnalysis() {
  const [sentimentData, setSentimentData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadSentiment() {
      try {
        const sample = await getActiveTranscript();
        const data = await evaluationService.evaluateSentiment(sample.segments);
        setSentimentData(data);
      } catch (err) {
        console.warn('Sentiment analysis error:', err.message);
      } finally {
        setLoading(false);
      }
    }
    loadSentiment();
  }, []);

  const speakersList = sentimentData?.speakers ? Object.entries(sentimentData.speakers) : [];

  // Chart data for tone distribution
  const chartData = speakersList.map(([spk, dist]) => ({
    name: spk,
    Positive: Math.round(dist.Positive ?? 0),
    Neutral: Math.round(dist.Neutral ?? 0),
    Negative: Math.round(dist.Negative ?? 0)
  }));

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <SourceBar />
      {/* Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #1A284F 100%)', color: 'white' }}>
        <div>
          <div className="badge-ai" style={{ backgroundColor: 'rgba(232, 162, 59, 0.2)', color: '#FBBF24', border: '1px solid rgba(232, 162, 59, 0.3)', marginBottom: '8px' }}>
            Module 5 &middot; VADER Sentiment Polarity
          </div>
          <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Sentiment &amp; Tone Distribution Analysis</h2>
          <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
            Measures positive, neutral, and negative sentence-level tone across speaking turns using VADER compound score polarity (+0.05 / -0.05).
          </p>
        </div>
      </div>

      {/* Tone Distribution Chart & Summary */}
      <div className="analytics-grid">
        <div className="card">
          <div className="card-header">
            <div className="card-title">
              <BarChart3 size={18} color="var(--primary)" />
              <span>Participant Tone Share Distribution (%)</span>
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
                <Bar dataKey="Positive" fill="#16A36A" stackId="a" radius={[0, 0, 0, 0]} />
                <Bar dataKey="Neutral" fill="#94A3B8" stackId="a" radius={[0, 0, 0, 0]} />
                <Bar dataKey="Negative" fill="#E05252" stackId="a" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
          <div>
            <h3 style={{ fontSize: '15px', fontWeight: 700, marginBottom: '12px' }}>Methodology Note</h3>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '12px' }}>
              VADER examines lexicon sentiment intensity tailored to grammatical patterns. Sentences with a compound polarity &ge; +0.05 are classified as Positive, &le; -0.05 as Negative, and intermediate as Neutral.
            </p>
            <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
              In professional academic group discussions, a predominantly Neutral to Constructively Positive tone is considered standard and objective.
            </p>
          </div>

          <div style={{ padding: '10px 14px', borderRadius: 'var(--radius-md)', backgroundColor: 'var(--card-bg-subtle)', border: '1px solid var(--border-color)', fontSize: '12px', color: 'var(--text-muted)' }}>
            Note: Sentiment analysis measures the tone of the words spoken; it does not measure a person's inner emotions or personality.
          </div>
        </div>
      </div>

      {/* Sentence-by-Sentence Sentiment Breakdown */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Smile size={18} color="var(--primary)" />
            <span>Sentence-Level Polarity Log</span>
          </div>
          <span className="badge-ai">{sentimentData?.sentence_details?.length || 0} Sentences Parsed</span>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '140px' }}>Speaker</th>
                <th>Sentence Text</th>
                <th style={{ width: '120px' }}>Compound Score</th>
                <th style={{ width: '120px', textAlign: 'right' }}>Classification</th>
              </tr>
            </thead>
            <tbody>
              {sentimentData?.sentence_details?.map((item, idx) => (
                <tr key={idx}>
                  <td style={{ fontWeight: 700, color: 'var(--primary)' }}>{item.speaker}</td>
                  <td style={{ lineHeight: 1.4, fontSize: '13px' }}>{item.sentence}</td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>
                    {item.compound >= 0 ? `+${item.compound.toFixed(2)}` : item.compound.toFixed(2)}
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <span className={`status-badge ${item.label === 'Positive' ? 'completed' : item.label === 'Negative' ? 'danger' : 'draft'}`}>
                      {item.label}
                    </span>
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
