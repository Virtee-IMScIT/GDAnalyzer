import React, { useState, useEffect } from 'react';
import SourceBar from '../../components/SourceBar';
import { getActiveTranscript } from '../../services/transcriptSource';
import {
  Users,
  Clock,
  Sliders,
  CheckCircle2,
  AlertCircle,
  Play,
  RotateCcw,
  Sparkles,
  ArrowRight
} from 'lucide-react';
import { evaluationService } from '../../services/api';

export default function SpeakerIdentification() {
  const [segments, setSegments] = useState([]);
  const [slotSeconds, setSlotSeconds] = useState(120);
  const [speakerData, setSpeakerData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      try {
        const sample = await getActiveTranscript();
        setSegments(sample.segments);
        const analyzed = await evaluationService.evaluateSpeakers(sample.segments, 120);
        setSpeakerData(analyzed);
      } catch (err) {
        console.warn('Speaker analysis error:', err.message);
      } finally {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  const handleRecalculate = async () => {
    setLoading(true);
    try {
      const analyzed = await evaluationService.evaluateSpeakers(segments, slotSeconds);
      setSpeakerData(analyzed);
    } catch (err) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <SourceBar />
      {/* Header Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #19274E 100%)', color: 'white' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <div className="badge-ai" style={{ backgroundColor: 'rgba(56, 189, 248, 0.15)', color: '#38BDF8', border: '1px solid rgba(56, 189, 248, 0.3)', marginBottom: '8px' }}>
              Module 1 &middot; Core Pipeline
            </div>
            <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Speaker Identification &amp; 2-Minute Time Tracking</h2>
            <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
              Detects who is speaking, calculates aggregate duration, and benchmarks time utilization against the standard 120s slot.
            </p>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '6px', fontSize: '13px' }}>
              <span>Slot Limit:</span>
              <input
                type="number"
                min={30}
                max={300}
                step={10}
                value={slotSeconds}
                onChange={(e) => setSlotSeconds(parseInt(e.target.value || 120))}
                style={{ width: '80px', padding: '6px 8px', borderRadius: 'var(--radius-sm)', border: '1px solid #475569', backgroundColor: '#1E293B', color: 'white' }}
              />
              <span>sec</span>
            </div>
            <button className="btn btn-primary btn-sm" onClick={handleRecalculate} disabled={loading}>
              <RotateCcw size={14} />
              <span>Recalculate</span>
            </button>
          </div>
        </div>
      </div>

      {/* Participant Utilization Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '20px' }}>
        {speakerData?.participants?.map((p, idx) => {
          const util = p.time_utilization || {};
          const pct = util.utilization_pct || 0;
          return (
            <div key={idx} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div className="avatar-large-circle" style={{ width: '40px', height: '40px', fontSize: '16px' }}>
                    {p.speaker.charAt(0)}
                  </div>
                  <div>
                    <h3 style={{ fontSize: '15px', fontWeight: 700 }}>{p.speaker}</h3>
                    <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>{p.turns} Speaking Turns</span>
                  </div>
                </div>
                <span className={`status-badge ${pct > 100 ? 'danger' : pct > 50 ? 'completed' : 'scheduled'}`}>
                  {pct}% Utilized
                </span>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: 'var(--text-secondary)' }}>
                  <span>Speaking Time</span>
                  <span className="font-semibold text-primary">{Math.round(p.speaking_seconds || 0)}s / {slotSeconds}s</span>
                </div>
                <div className="progress-bar-wrapper">
                  <div
                    className={`progress-bar-fill ${pct > 100 ? 'danger' : pct > 50 ? 'success' : 'primary'}`}
                    style={{ width: `${Math.min(100, pct)}%` }}
                  ></div>
                </div>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '10px', fontSize: '12.5px', paddingTop: '10px', borderTop: '1px solid var(--border-light)' }}>
                <div>
                  <span style={{ color: 'var(--text-muted)' }}>Share of Talk:</span>
                  <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{p.time_share_pct ? `${p.time_share_pct}%` : 'N/A'}</div>
                </div>
                <div>
                  <span style={{ color: 'var(--text-muted)' }}>Total Words:</span>
                  <div style={{ fontWeight: 700, color: 'var(--text-primary)' }}>{p.words} words</div>
                </div>
              </div>
            </div>
          );
        })}
      </div>

      {/* Merged Speaking Turns Timeline */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Clock size={18} color="var(--primary)" />
            <span>Merged Speaking Turns Sequence (2.0s Gap Rule)</span>
          </div>
          <span className="badge-ai">{speakerData?.total_turns || 0} Turns Synthesized</span>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '80px' }}>Turn #</th>
                <th style={{ width: '120px' }}>Timestamps</th>
                <th style={{ width: '140px' }}>Speaker</th>
                <th>Verbatim Utterance</th>
                <th style={{ width: '100px', textAlign: 'right' }}>Words</th>
              </tr>
            </thead>
            <tbody>
              {speakerData?.turns?.map((t, idx) => (
                <tr key={idx}>
                  <td style={{ fontWeight: 600, color: 'var(--text-muted)' }}>#{idx + 1}</td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
                    {t.start !== null ? `${Math.round(t.start)}s - ${Math.round(t.end)}s` : 'Estimated'}
                  </td>
                  <td>
                    <span style={{ fontWeight: 700, color: 'var(--primary)' }}>{t.speaker}</span>
                  </td>
                  <td style={{ lineHeight: 1.5 }}>{t.text}</td>
                  <td style={{ textAlign: 'right', fontWeight: 600 }}>{t.words}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
