import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Calendar,
  Clock,
  Users,
  Sliders,
  CheckCircle2,
  Sparkles,
  ArrowRight,
  Plus,
  Trash2,
  Info
} from 'lucide-react';
import { sessionService, settingsService, participantService } from '../../services/api';

export default function CreateGDSession() {
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const localNow = () => { const d = new Date(); d.setMinutes(d.getMinutes() - d.getTimezoneOffset()); return d.toISOString().slice(0, 16); };
  const [formData, setFormData] = useState({
    title: '', topic: '', description: '',
    scheduled_local: localNow(),
    duration_seconds: 600, slot_seconds: 120, expected_participants: 4,
    relevance_threshold: 0.45, borderline_threshold: 0.30
  });
  const [participants, setParticipants] = useState([]);
  const [known, setKnown] = useState([]);

  // Start from the user's saved defaults and offer their existing participants as suggestions.
  useEffect(() => {
    settingsService.getSettings().then(st => setFormData(f => ({
      ...f, slot_seconds: st.default_slot_seconds ?? f.slot_seconds, expected_participants: st.default_expected_participants ?? f.expected_participants,
      relevance_threshold: st.relevance_threshold ?? f.relevance_threshold, borderline_threshold: st.borderline_threshold ?? f.borderline_threshold,
    }))).catch(() => {});
    participantService.listParticipants().then(l => setKnown(l.map(p => p.name))).catch(() => {});
  }, []);

  const [newParticipant, setNewParticipant] = useState('');

  const handleAddParticipant = () => {
    if (newParticipant.trim() && !participants.includes(newParticipant.trim())) {
      setParticipants([...participants, newParticipant.trim()]);
      setNewParticipant('');
    }
  };

  const handleRemoveParticipant = (idx) => {
    setParticipants(participants.filter((_, i) => i !== idx));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (formData.title.trim().length < 3) return setError('Please enter a session title (at least 3 characters).');
    if (formData.topic.trim().length < 3) return setError('Please enter the discussion topic (at least 3 characters).');
    if (!(Number(formData.duration_seconds) >= 60)) return setError('Duration must be at least 1 minute.');
    if (!(Number(formData.slot_seconds) >= 30)) return setError('Each speaking slot must be at least 30 seconds.');
    if (participants.length === 0) return setError('Add at least one participant so the session can be run and evaluated.');

    setSubmitting(true);
    try {
      const { scheduled_local, ...rest } = formData;
      const payload = {
        ...rest,
        scheduled_time: scheduled_local ? new Date(scheduled_local).toISOString() : undefined,
        expected_participants: participants.length || formData.expected_participants,
        participant_names: participants
      };
      const created = await sessionService.createSession(payload);
      navigate(`/evaluation/live?session_id=${created.id}`);
    } catch (err) {
      setError(err.message || 'Failed to create GD session.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: '840px', margin: '0 auto' }}>
      <div className="card">
        <div style={{ borderBottom: '1px solid var(--border-color)', paddingBottom: '16px', marginBottom: '24px' }}>
          <h2 style={{ fontSize: 'var(--text-xl)', fontWeight: 800 }}>Create New GD Assessment Session</h2>
          <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginTop: '4px' }}>
            Configure discussion topic, speaking-time slot rules, participant roster, and NLP relevance thresholds.
          </p>
        </div>

        {error && (
          <div className="auth-alert error" style={{ marginBottom: '20px' }}>
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '22px' }}>
          {/* Topic & Title */}
          <div className="form-group">
            <label className="form-label" htmlFor="title">Session Title</label>
            <input
              id="title"
              type="text"
              required
              className="form-control"
              placeholder="e.g. Campus Round 1 - AI in Healthcare"
              value={formData.title}
              onChange={(e) => setFormData({ ...formData, title: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="topic">Discussion Topic (Target for NLP Semantic Similarity)</label>
            <textarea
              id="topic"
              required
              rows={3}
              className="form-control"
              placeholder="State the core question or prompt given to the participants..."
              value={formData.topic}
              onChange={(e) => setFormData({ ...formData, topic: e.target.value })}
            />
            <span className="form-helper">
              Module 4 compares every speaking turn against this text using Sentence-Transformers embeddings.
            </span>
          </div>

          {/* Time & Slot Configuration (2-Minute Rule) */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '20px' }}>
            <div className="form-group">
              <label className="form-label">Total Duration (Minutes)</label>
              <input
                type="number"
                min={1}
                max={60}
                className="form-control"
                value={Math.round(formData.duration_seconds / 60)}
                onChange={(e) => setFormData({ ...formData, duration_seconds: parseInt(e.target.value || 10) * 60 })}
              />
              <span className="form-helper">Typical round: 10 minutes</span>
            </div>

            <div className="form-group">
              <label className="form-label">Allotted Slot per Participant (Seconds)</label>
              <input
                type="number"
                min={30}
                max={300}
                step={10}
                className="form-control"
                value={formData.slot_seconds}
                onChange={(e) => setFormData({ ...formData, slot_seconds: parseInt(e.target.value || 120) })}
              />
              <span className="form-helper">Standard GD: 120s (2 minutes per participant)</span>
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="gd-date">Session Date &amp; Time</label>
            <input id="gd-date" type="datetime-local" className="form-control" value={formData.scheduled_local}
              onChange={(e) => setFormData({ ...formData, scheduled_local: e.target.value })} />
          </div>

          {/* Participant Assignment */}
          <div className="form-group">
            <datalist id="known-participants">{known.map(n => <option key={n} value={n} />)}</datalist>
            <label className="form-label">Assigned Participants ({participants.length})</label>
            <div style={{ display: 'flex', gap: '10px', marginBottom: '12px' }}>
              <input
                type="text"
                className="form-control"
                list="known-participants"
                placeholder="Enter participant name..."
                value={newParticipant}
                onChange={(e) => setNewParticipant(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); handleAddParticipant(); } }}
              />
              <button type="button" className="btn btn-secondary" onClick={handleAddParticipant}>
                <Plus size={16} />
                <span>Add</span>
              </button>
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {participants.map((p, idx) => (
                <span
                  key={idx}
                  style={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: '8px',
                    padding: '6px 12px',
                    backgroundColor: 'var(--card-bg-subtle)',
                    border: '1px solid var(--border-color)',
                    borderRadius: 'var(--radius-full)',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  <span>{p}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveParticipant(idx)}
                    style={{ color: 'var(--danger)', display: 'flex' }}
                  >
                    <Trash2 size={13} />
                  </button>
                </span>
              ))}
            </div>
          </div>

          {/* NLP Relevance Thresholds */}
          <div style={{ padding: '16px', backgroundColor: 'var(--card-bg-subtle)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px', fontSize: '13.5px', fontWeight: 600 }}>
              <Sliders size={16} color="var(--primary)" />
              <span>Sentence-Transformers Similarity Thresholds</span>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
              <div>
                <label className="form-label" style={{ fontSize: '12.5px' }}>Relevant Threshold ({formData.relevance_threshold})</label>
                <input
                  type="range"
                  min="0.30"
                  max="0.80"
                  step="0.05"
                  style={{ width: '100%' }}
                  value={formData.relevance_threshold}
                  onChange={(e) => setFormData({ ...formData, relevance_threshold: parseFloat(e.target.value) })}
                />
                <span className="form-helper">&ge; this similarity is classified "Relevant"</span>
              </div>

              <div>
                <label className="form-label" style={{ fontSize: '12.5px' }}>Borderline Threshold ({formData.borderline_threshold})</label>
                <input
                  type="range"
                  min="0.10"
                  max="0.45"
                  step="0.05"
                  style={{ width: '100%' }}
                  value={formData.borderline_threshold}
                  onChange={(e) => setFormData({ ...formData, borderline_threshold: parseFloat(e.target.value) })}
                />
                <span className="form-helper">Below this is marked "Off-Topic"</span>
              </div>
            </div>
          </div>

          {/* Submit Actions */}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '12px', paddingTop: '16px', borderTop: '1px solid var(--border-color)' }}>
            <button type="button" className="btn btn-secondary" onClick={() => navigate('/sessions')}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Creating Session...' : 'Create & Save Session'}
              <ArrowRight size={16} />
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
