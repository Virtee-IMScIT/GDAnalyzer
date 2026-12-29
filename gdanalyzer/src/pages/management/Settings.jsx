import React, { useEffect, useState } from 'react';
import { settingsService, historyService } from '../../services/api';
import ConfirmDialog from '../../components/ConfirmDialog';
import { ErrorBox, OkBox } from '../../components/AuthBits';

const WEIGHTS = [['relevance', 'Topic relevance'], ['participation', 'Participation'], ['structure', 'Reasoning structure'], ['initiative', 'Initiative'], ['speech_quality', 'Speech quality'], ['novelty', 'Contribution novelty']];

export default function Settings() {
  const [s, setS] = useState(null);
  const [error, setError] = useState('');
  const [ok, setOk] = useState('');
  const [saving, setSaving] = useState(false);
  const [wipe, setWipe] = useState(false);

  useEffect(() => { settingsService.getSettings().then(setS).catch(e => setError(e.message)); }, []);
  if (!s) return error ? <div className="rs-alert" role="alert">{error}</div> : <div className="rs-skeleton" style={{ height: 320 }} aria-busy="true" />;

  const set = (k, v) => setS(p => ({ ...p, [k]: v }));
  const w = s.score_weights || {};
  const total = Math.round(WEIGHTS.reduce((n, [k]) => n + (Number(w[k]) || 0) * 100, 0));

  const save = async (e) => {
    e.preventDefault(); setError(''); setOk('');
    if (total !== 100) return setError(`Scoring weights must add up to 100%. They currently add up to ${total}%.`);
    if (Number(s.borderline_threshold) > Number(s.relevance_threshold)) return setError('The borderline threshold cannot be higher than the relevance threshold.');
    setSaving(true);
    try {
      const saved = await settingsService.updateSettings({
        default_slot_seconds: Number(s.default_slot_seconds), default_expected_participants: Number(s.default_expected_participants),
        relevance_threshold: Number(s.relevance_threshold), borderline_threshold: Number(s.borderline_threshold),
        score_weights: w, whisper_model_size: s.whisper_model_size, privacy_consent_required: !!s.privacy_consent_required,
      });
      setS(saved); setOk('Settings saved. They apply to evaluations that don’t set their own values.');
    } catch (err) { setError(err.message); } finally { setSaving(false); }
  };

  const wipeAll = async () => {
    try { const r = await historyService.clearHistory(); setOk(r.message); } catch (err) { setError(err.message); } finally { setWipe(false); }
  };

  return (
    <div>
      <span className="rs-pill">Management</span>
      <h1 className="rs-h1">Settings</h1>
      <p className="rs-sub-h">Defaults used when an evaluation doesn’t specify its own values.</p>
      <ErrorBox>{error}</ErrorBox><OkBox>{ok}</OkBox>

      <form onSubmit={save}>
        <div className="rs-live-grid" style={{ marginTop: 20 }}>
          <section className="rs-card">
            <h2 className="rs-card-title">AI Analysis</h2>
            <div className="rs-formgrid">
              <label>Speaking slot (seconds)<input type="number" min="30" max="600" value={s.default_slot_seconds} onChange={e => set('default_slot_seconds', e.target.value)} /></label>
              <label>Expected participants<input type="number" min="1" max="30" value={s.default_expected_participants} onChange={e => set('default_expected_participants', e.target.value)} /></label>
              <label>Relevant threshold (0–1)<input type="number" min="0" max="1" step="0.05" value={s.relevance_threshold} onChange={e => set('relevance_threshold', e.target.value)} /></label>
              <label>Borderline threshold (0–1)<input type="number" min="0" max="1" step="0.05" value={s.borderline_threshold} onChange={e => set('borderline_threshold', e.target.value)} /></label>
              <label>Speech-to-text model<select value={s.whisper_model_size} onChange={e => set('whisper_model_size', e.target.value)}>{['tiny', 'base', 'small', 'medium'].map(m => <option key={m}>{m}</option>)}</select></label>
            </div>
          </section>
          <section className="rs-card">
            <h2 className="rs-card-title">Scoring weights <span className={`rs-status ${total === 100 ? '' : 'scheduled'}`}>{total}%</span></h2>
            {WEIGHTS.map(([k, label]) => (
              <label key={k} className="rs-weight">{label}
                <input type="number" min="0" max="100" value={Math.round((Number(w[k]) || 0) * 100)} onChange={e => set('score_weights', { ...w, [k]: Number(e.target.value) / 100 })} aria-label={`${label} weight percent`} /><span>%</span>
              </label>))}
          </section>
        </div>
        <div className="rs-live-grid" style={{ marginTop: 20 }}>
          <section className="rs-card">
            <h2 className="rs-card-title">Privacy</h2>
            <label className="rs-check"><input type="checkbox" checked={!!s.privacy_consent_required} onChange={e => set('privacy_consent_required', e.target.checked)} /> Require participant consent before evaluating audio or video</label>
          </section>
          <section className="rs-card">
            <h2 className="rs-card-title">Data management</h2>
            <p className="rs-note-text" style={{ marginTop: 0 }}>Permanently delete all of your sessions, evaluations and reports. Participants are kept.</p>
            <button type="button" className="rs-btn" style={{ color: '#E5484D', marginTop: 10 }} onClick={() => setWipe(true)}>Delete all my sessions…</button>
          </section>
        </div>
        <div style={{ marginTop: 20 }}><button className="rs-btn rs-btn--primary" disabled={saving}>{saving ? 'Saving…' : 'Save Settings'}</button></div>
      </form>

      <ConfirmDialog open={wipe} title="Delete all sessions?" confirmLabel="Delete everything" onCancel={() => setWipe(false)} onConfirm={wipeAll}
        message="Every session you own, with its evaluations and reports, will be permanently deleted. This cannot be undone." />
    </div>
  );
}
