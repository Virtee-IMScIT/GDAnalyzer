import React, { useState, useEffect } from 'react';
import SourceBar from '../../components/SourceBar';
import { getActiveTranscript } from '../../services/transcriptSource';
import {
  Mic,
  Upload,
  Download,
  FileText,
  Play,
  RotateCcw,
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Edit2,
  Trash2,
  Plus
} from 'lucide-react';
import { evaluationService } from '../../services/api';

export default function SpeechToText() {
  const [activeTab, setActiveTab] = useState('paste'); // 'upload' or 'paste'
  const [modelSize, setModelSize] = useState('base');
  const [pastedText, setPastedText] = useState('');
  const [segments, setSegments] = useState([]);
  const [loading, setLoading] = useState(false);
  const [editingIdx, setEditingIdx] = useState(null);
  const [statusMessage, setStatusMessage] = useState('');

  useEffect(() => {
    async function loadDefault() {
      try {
        const res = await getActiveTranscript();
        setPastedText(res.raw_text);
        setSegments(res.segments);
      } catch (err) {
        console.warn('Error loading sample transcript:', err.message);
      }
    }
    loadDefault();
  }, []);

  const handleParseText = async () => {
    if (!pastedText.trim()) return;
    setLoading(true);
    setStatusMessage('');
    try {
      const res = await evaluationService.transcribeMedia(pastedText, true);
      setSegments(res.segments);
      setStatusMessage(`Successfully parsed ${res.segment_count} timestamped speech segments.`);
    } catch (err) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setLoading(true);
    setStatusMessage(`Uploading and transcribing with Faster-Whisper (${modelSize})...`);
    try {
      const res = await evaluationService.transcribeMedia(file, false, modelSize);
      setSegments(res.segments);
      setStatusMessage(`Transcription complete: ${res.segment_count} speech segments identified.`);
    } catch (err) {
      alert(`Transcription note: ${err.message}. You can also paste or edit transcript text directly.`);
    } finally {
      setLoading(false);
    }
  };

  const handleSegmentUpdate = (idx, field, value) => {
    setSegments(prev => prev.map((s, i) => i === idx ? { ...s, [field]: value } : s));
  };

  const handleDownloadTranscript = () => {
    const textContent = segments.map(s => {
      const startMin = Math.floor((s.start || 0) / 60);
      const startSec = Math.floor((s.start || 0) % 60);
      const ts = `[${startMin.toString().padStart(2, '0')}:${startSec.toString().padStart(2, '0')}]`;
      return `${ts} ${s.speaker || 'Unlabelled'}: ${s.text}`;
    }).join('\n');

    const blob = new Blob([textContent], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'GDAnalyzer_Transcript.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <SourceBar />
      {/* Banner */}
      <div className="card" style={{ background: 'linear-gradient(135deg, #101A35 0%, #1A284F 100%)', color: 'white' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
          <div>
            <div className="badge-ai" style={{ backgroundColor: 'rgba(135, 85, 232, 0.2)', color: '#C084FC', border: '1px solid rgba(135, 85, 232, 0.3)', marginBottom: '8px' }}>
              Module 2 &middot; Faster-Whisper
            </div>
            <h2 style={{ color: 'white', fontSize: '22px', fontWeight: 800 }}>Speech-to-Text Transcription</h2>
            <p style={{ color: '#94A3B8', fontSize: '14px', marginTop: '4px' }}>
              Convert recorded discussions into timestamped speaker turns with Faster-Whisper or ingest formatted transcripts.
            </p>
          </div>

          <div style={{ display: 'flex', gap: '10px' }}>
            <button className="btn btn-secondary btn-sm" onClick={handleDownloadTranscript} disabled={segments.length === 0}>
              <Download size={14} />
              <span>Export Transcript (.txt)</span>
            </button>
          </div>
        </div>
      </div>

      {/* Ingestion Mode Tabs */}
      <div className="card">
        <div className="tabs-nav">
          <button
            className={`tab-btn ${activeTab === 'paste' ? 'active' : ''}`}
            onClick={() => setActiveTab('paste')}
          >
            <FileText size={16} />
            <span>Paste / Edit Transcript Text</span>
          </button>
          <button
            className={`tab-btn ${activeTab === 'upload' ? 'active' : ''}`}
            onClick={() => setActiveTab('upload')}
          >
            <Upload size={16} />
            <span>Upload Audio / Video File</span>
          </button>
        </div>

        {activeTab === 'paste' ? (
          <div>
            <div className="form-group">
              <label className="form-label">Timestamped Formatted Transcript</label>
              <textarea
                rows={7}
                className="form-control"
                style={{ fontFamily: 'var(--font-mono)', fontSize: '13px' }}
                value={pastedText}
                onChange={(e) => setPastedText(e.target.value)}
                placeholder="[00:00] Asha: Point one regarding AI automation...&#10;[00:15] Ben: I would like to add an alternate perspective..."
              />
              <span className="form-helper">Format: [MM:SS] SpeakerName: Content utterance</span>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button className="btn btn-primary" onClick={handleParseText} disabled={loading}>
                {loading ? 'Processing...' : 'Parse & Synchronize Segments'}
              </button>
            </div>
          </div>
        ) : (
          <div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 200px', gap: '20px', alignItems: 'center' }}>
              <div
                style={{
                  border: '2px dashed var(--border-color)',
                  borderRadius: 'var(--radius-lg)',
                  padding: '40px',
                  textAlign: 'center',
                  backgroundColor: 'var(--card-bg-subtle)'
                }}
              >
                <Upload size={36} color="var(--primary)" style={{ marginBottom: '12px' }} />
                <h3 style={{ fontSize: '16px', fontWeight: 700 }}>Upload Discussion Recording</h3>
                <p style={{ fontSize: '13px', marginTop: '4px', marginBottom: '16px' }}>
                  Supports .mp3, .wav, .m4a, .webm, .mp4 (up to 200MB)
                </p>
                <input
                  type="file"
                  id="audio-upload"
                  accept="audio/*,video/*"
                  onChange={handleFileUpload}
                  style={{ display: 'none' }}
                />
                <label htmlFor="audio-upload" className="btn btn-primary btn-sm">
                  Choose File
                </label>
              </div>

              <div className="card" style={{ padding: '16px', backgroundColor: 'var(--card-bg-subtle)' }}>
                <label className="form-label" style={{ fontSize: '12px' }}>Whisper Model Size</label>
                <select
                  className="form-control"
                  style={{ fontSize: '13px', padding: '6px' }}
                  value={modelSize}
                  onChange={(e) => setModelSize(e.target.value)}
                >
                  <option value="tiny">tiny (Fastest)</option>
                  <option value="base">base (Balanced)</option>
                  <option value="small">small (Accurate)</option>
                </select>
                <span className="form-helper" style={{ fontSize: '11px', marginTop: '6px' }}>
                  Processed with CPU int8 quantization
                </span>
              </div>
            </div>
          </div>
        )}

        {statusMessage && (
          <div className="auth-alert success" style={{ marginTop: '16px', marginBottom: 0 }}>
            <CheckCircle2 size={16} />
            <span>{statusMessage}</span>
          </div>
        )}
      </div>

      {/* Timestamped Speech Segments Editor Table */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">
            <Mic size={18} color="var(--primary)" />
            <span>Segment Inspector &amp; Speaker Attribution ({segments.length} lines)</span>
          </div>
          <span className="badge-ai">Human-in-the-Loop Verification</span>
        </div>

        <div className="table-container" style={{ border: 'none' }}>
          <table className="data-table">
            <thead>
              <tr>
                <th style={{ width: '80px' }}>Start</th>
                <th style={{ width: '80px' }}>End</th>
                <th style={{ width: '160px' }}>Speaker Label</th>
                <th>Transcript Content</th>
                <th style={{ width: '80px', textAlign: 'right' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {segments.map((seg, idx) => (
                <tr key={idx}>
                  <td style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
                    {seg.start !== null && seg.start !== undefined ? `${Math.round(seg.start)}s` : '--'}
                  </td>
                  <td style={{ fontFamily: 'var(--font-mono)', fontSize: '12px' }}>
                    {seg.end !== null && seg.end !== undefined ? `${Math.round(seg.end)}s` : '--'}
                  </td>
                  <td>
                    <input
                      type="text"
                      className="form-control"
                      style={{ padding: '4px 8px', fontSize: '13px', fontWeight: 600 }}
                      value={seg.speaker || ''}
                      onChange={(e) => handleSegmentUpdate(idx, 'speaker', e.target.value)}
                      placeholder="Speaker Name"
                    />
                  </td>
                  <td>
                    <textarea
                      rows={2}
                      className="form-control"
                      style={{ padding: '6px 8px', fontSize: '13px', width: '100%', resize: 'vertical' }}
                      value={seg.text || ''}
                      onChange={(e) => handleSegmentUpdate(idx, 'text', e.target.value)}
                    />
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <button
                      className="btn btn-secondary btn-sm btn-icon"
                      onClick={() => setSegments(segments.filter((_, i) => i !== idx))}
                      title="Remove Segment"
                    >
                      <Trash2 size={13} color="var(--danger)" />
                    </button>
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
