import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Play, Pause, Square, Video, VideoOff, Mic, Send, UserPlus, Timer } from 'lucide-react';
import { sessionService, evaluationService } from '../../services/api';
import ConfirmDialog from '../../components/ConfirmDialog';
import { formatDateTime } from '../../utils/format';

const mmss = (t) => `${String(Math.floor(Math.max(0, t) / 60)).padStart(2, '0')}:${String(Math.floor(Math.max(0, t) % 60)).padStart(2, '0')}`;

export default function LiveMonitoring() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [sessions, setSessions] = useState(null);
  const [session, setSession] = useState(null);
  const [speakers, setSpeakers] = useState([]);           // labels
  const [newSpeaker, setNewSpeaker] = useState('');
  const [phase, setPhase] = useState('idle');             // idle | running | paused | ended
  const [elapsed, setElapsed] = useState(0);
  const [active, setActive] = useState(null);             // active speaker label
  const [turns, setTurns] = useState([]);                 // {speaker,start,end,text}
  const [line, setLine] = useState('');
  const [features, setFeatures] = useState(null);
  const [cam, setCam] = useState(false);
  const [confirmEnd, setConfirmEnd] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const videoRef = useRef(null);
  const sid = params.get('session_id');

  /* ---------- load sessions + module availability ---------- */
  useEffect(() => {
    sessionService.listSessions().then(l => setSessions(l.filter(s => s.status !== 'completed'))).catch(e => { setError(e.message); setSessions([]); });
    evaluationService.getVisualStatus().then(d => setFeatures(d.feature_status || [])).catch(() => setFeatures([]));
  }, []);

  useEffect(() => {
    if (!sid) { setSession(null); return; }
    sessionService.getSession(sid).then(s => {
      setSession(s);
      setSpeakers((s.participants || []).map(p => p.speaker_label || p.name).filter(Boolean));
      setPhase('idle'); setElapsed(0); setTurns([]); setActive(null);
    }).catch(e => setError(e.message));
  }, [sid]);

  /* ---------- clock ---------- */
  useEffect(() => {
    if (phase !== 'running') return undefined;
    const t = setInterval(() => setElapsed(e => e + 1), 1000);
    return () => clearInterval(t);
  }, [phase]);

  /* warn before losing an in-progress session */
  useEffect(() => {
    const fn = (e) => { if (phase === 'running' || phase === 'paused') { e.preventDefault(); e.returnValue = ''; } };
    window.addEventListener('beforeunload', fn);
    return () => window.removeEventListener('beforeunload', fn);
  }, [phase]);

  /* ---------- camera preview (local only, never recorded or uploaded) ---------- */
  const toggleCam = async () => {
    if (cam) { videoRef.current?.srcObject?.getTracks().forEach(t => t.stop()); if (videoRef.current) videoRef.current.srcObject = null; setCam(false); return; }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      if (videoRef.current) videoRef.current.srcObject = stream;
      setCam(true);
    } catch { setError('Camera permission was not granted, so no preview is shown.'); }
  };
  useEffect(() => () => videoRef.current?.srcObject?.getTracks().forEach(t => t.stop()), []);

  /* ---------- turn tracking ---------- */
  const closeOpenTurn = useCallback((list, at) => list.map((t, i) => (i === list.length - 1 && t.end == null ? { ...t, end: at } : t)), []);
  const openTurn = (list, speaker, at) => [...list, { speaker, start: at, end: null, text: '' }];

  const start = async () => {
    setError(null);
    try { await sessionService.updateSession(session.id, { status: 'active' }); } catch (e) { return setError(e.message); }
    setPhase('running'); setElapsed(0); setTurns(active ? openTurn([], active, 0) : []);
  };
  const pause = () => { setTurns(t => closeOpenTurn(t, elapsed)); setPhase('paused'); };
  const resume = () => { setTurns(t => (active ? openTurn(closeOpenTurn(t, elapsed), active, elapsed) : t)); setPhase('running'); };
  const pickSpeaker = (name) => {
    if (name === active) return;
    setActive(name);
    if (phase === 'running') setTurns(t => openTurn(closeOpenTurn(t, elapsed), name, elapsed));
  };
  const addLine = (e) => {
    e.preventDefault();
    const text = line.trim();
    if (!text || phase !== 'running' || !active) return;
    setTurns(t => t.map((x, i) => (i === t.length - 1 && x.end == null ? { ...x, text: `${x.text} ${text}`.trim() } : x)));
    setLine('');
  };
  const addSpeaker = (e) => {
    e.preventDefault();
    const n = newSpeaker.trim();
    if (n && !speakers.includes(n)) setSpeakers(s => [...s, n]);
    setNewSpeaker('');
  };

  /* ---------- derived stats (real, from marked turns) ---------- */
  const slot = session?.slot_seconds || 120;
  const used = useMemo(() => {
    const m = Object.fromEntries(speakers.map(s => [s, 0]));
    turns.forEach(t => { m[t.speaker] = (m[t.speaker] || 0) + ((t.end ?? elapsed) - t.start); });
    return m;
  }, [turns, speakers, elapsed]);
  const totalUsed = Object.values(used).reduce((a, b) => a + b, 0);
  const remaining = (session?.duration_seconds || 0) - elapsed;
  const textTurns = turns.filter(t => t.text);

  /* ---------- end + evaluate ---------- */
  const finish = async () => {
    setBusy(true); setError(null);
    const closed = closeOpenTurn(turns, elapsed);
    setTurns(closed); setPhase('ended');
    try {
      const segments = closed.filter(t => t.text).map(t => ({ start: t.start, end: Math.max(t.end ?? elapsed, t.start + 1), speaker: t.speaker, text: t.text }));
      if (segments.length === 0) {
        await sessionService.updateSession(session.id, { status: 'draft' });
        setConfirmEnd(false); setBusy(false);
        return setError('Session ended without any transcript text, so no evaluation could be produced. Add text next time, or use Speech-to-Text to transcribe a recording.');
      }
      await evaluationService.runCompleteEvaluation({ session_id: session.id, topic: session.topic, segments, slot_seconds: slot, expected_participants: speakers.length || undefined });
      await sessionService.updateSession(session.id, { status: 'completed' });
      navigate(`/results/individual?session_id=${session.id}`);
    } catch (e) { setError(e.message); setBusy(false); setConfirmEnd(false); }
  };

  /* ---------- render ---------- */
  if (!sid) {
    return (
      <div>
        <span className="rs-pill">Evaluation</span><h1 className="rs-h1">Live Monitoring</h1>
        <p className="rs-sub-h">Choose a session to run and track in real time.</p>
        {error && <div className="rs-alert" role="alert" style={{ margin: '16px 0' }}>{error}</div>}
        <section className="rs-card" style={{ marginTop: 20 }}>
          {!sessions ? <div className="rs-skeleton" style={{ height: 80 }} /> : sessions.length === 0
            ? <div className="rs-empty">No sessions are ready to run. <Link to="/sessions/create">Create a session</Link> first.</div>
            : sessions.map(s => (
              <button key={s.id} className="rs-list-link" style={{ width: '100%', background: 'none', border: 0, textAlign: 'left', cursor: 'pointer' }} onClick={() => setParams({ session_id: s.id })}>
                <span className="rs-tile"><Play size={16} /></span>
                <span style={{ flex: 1 }}><strong>{s.title || s.topic}</strong><small>{formatDateTime(s.scheduled_time || s.created_at)} · {Math.round((s.duration_seconds || 0) / 60)} min · {s.status}</small></span>
              </button>))}
        </section>
      </div>
    );
  }
  if (!session) return error ? <div className="rs-alert" role="alert">{error}</div> : <div className="rs-skeleton" style={{ height: 300 }} aria-busy="true" />;

  const running = phase === 'running', paused = phase === 'paused', live = running || paused;
  return (
    <div>
      <div className="rs-dash-head">
        <div>
          <span className="rs-pill">Evaluation › Live Monitoring</span>
          <h1 className="rs-h1">{session.title}</h1>
          <p className="rs-sub-h">Topic: <strong>{session.topic}</strong> · Slot {slot}s per speaker · {Math.round((session.duration_seconds || 0) / 60)} min session</p>
        </div>
        <div className="rs-card rs-timer" aria-live="off">
          <Timer size={22} color="#2F6BFF" />
          <div><small>{remaining >= 0 ? 'Time remaining' : 'Over time by'}</small><strong className={remaining < 0 ? 'over' : ''}>{mmss(Math.abs(remaining))}</strong></div>
          <span className={`rs-status ${running ? 'active' : paused ? 'scheduled' : 'draft'}`}>{running ? 'Running' : paused ? 'Paused' : 'Not started'}</span>
        </div>
      </div>

      {error && <div className="rs-alert" role="alert" style={{ marginBottom: 16 }}><span>{error}</span><button className="rs-btn rs-btn--sm" onClick={() => setError(null)}>Dismiss</button></div>}

      <div className="rs-live-grid">
        <section className="rs-card">
          <div className="rs-video">
            <video ref={videoRef} autoPlay muted playsInline style={{ display: cam ? 'block' : 'none' }} />
            {!cam && <div className="rs-video-off"><VideoOff size={34} /><span>Local camera preview is off</span></div>}
            {active && live && <span className="rs-active-tag"><Mic size={13} /> {active}</span>}
          </div>
          <div className="rs-controls">
            {!live && <button className="rs-btn rs-btn--primary" onClick={start} disabled={speakers.length === 0}><Play size={16} /> Start Session</button>}
            {running && <button className="rs-btn" onClick={pause}><Pause size={16} /> Pause</button>}
            {paused && <button className="rs-btn rs-btn--primary" onClick={resume}><Play size={16} /> Resume</button>}
            {live && <button className="rs-btn" style={{ color: '#E5484D' }} onClick={() => setConfirmEnd(true)}><Square size={16} /> End Session</button>}
            <button className="rs-btn" onClick={toggleCam} style={{ marginLeft: 'auto' }}>{cam ? <VideoOff size={16} /> : <Video size={16} />} {cam ? 'Stop preview' : 'Camera preview'}</button>
          </div>
          <p className="rs-note-text">The camera preview stays on this device: nothing is recorded, uploaded or analysed live. Facial and gesture analysis run on an uploaded video (see Facial / Gesture Analysis).</p>
          {speakers.length === 0 && <p className="rs-note-text">Add at least one participant below to start.</p>}
        </section>

        <section className="rs-card">
          <h2 className="rs-card-title">Participants <span className="rs-pill">{speakers.length}</span></h2>
          {speakers.map(n => {
            const u = Math.round(used[n] || 0), pct = Math.min(100, (u / slot) * 100), share = totalUsed ? Math.round(((used[n] || 0) / totalUsed) * 100) : 0;
            return (
              <button key={n} className={`rs-speaker ${active === n ? 'is-active' : ''}`} onClick={() => pickSpeaker(n)} aria-pressed={active === n} title="Mark as current speaker">
                <span className="rs-avatar" style={{ width: 34, height: 34, fontSize: 14 }}>{n.charAt(0).toUpperCase()}</span>
                <span style={{ flex: 1, minWidth: 0 }}>
                  <strong>{n}</strong>
                  <span className="rs-bar"><i style={{ width: `${pct}%`, background: u > slot ? '#E5484D' : '#2F6BFF' }} /></span>
                </span>
                <span className="rs-speaker-time">{mmss(u)}<small> / {mmss(slot)} · {share}%</small></span>
              </button>
            );
          })}
          <form className="rs-addspeaker" onSubmit={addSpeaker}>
            <input value={newSpeaker} onChange={e => setNewSpeaker(e.target.value)} placeholder="Add participant name" aria-label="Add participant name" disabled={live} />
            <button className="rs-btn rs-btn--sm" disabled={live || !newSpeaker.trim()}><UserPlus size={15} /> Add</button>
          </form>
          <p className="rs-note-text">Click a participant to mark them as the current speaker. Speaking time is measured from these marks.</p>
        </section>
      </div>

      <div className="rs-live-grid" style={{ marginTop: 20 }}>
        <section className="rs-card">
          <h2 className="rs-card-title">Transcript notes</h2>
          <form className="rs-addspeaker" onSubmit={addLine}>
            <input value={line} onChange={e => setLine(e.target.value)} disabled={!running || !active} aria-label="Transcript text for the current speaker"
              placeholder={running ? (active ? `What did ${active} say?` : 'Select the current speaker first') : 'Start the session to add transcript text'} />
            <button className="rs-btn rs-btn--primary rs-btn--sm" disabled={!running || !active || !line.trim()}><Send size={14} /> Add</button>
          </form>
          <div className="rs-transcript" aria-live="polite">
            {textTurns.length === 0 ? <div className="rs-empty">Typed lines appear here and are used for content, relevance and sentiment scoring when the session ends.</div>
              : textTurns.map((t, i) => <p key={i}><b>{mmss(t.start)} · {t.speaker}</b> {t.text}</p>)}
          </div>
        </section>

        <section className="rs-card">
          <h2 className="rs-card-title">AI module status</h2>
          <ul className="rs-modules">
            <li><span>Speaker time tracking</span><em className="ok">Live · manual marking</em></li>
            <li><span>Transcript</span><em className="ok">Live · typed notes</em></li>
            {(features || []).map(f => (
              <li key={f.feature} title={f.note}><span>{f.feature}</span><em className={/^available/i.test(f.status) ? 'ok' : 'off'}>{f.status}</em></li>
            ))}
          </ul>
          <p className="rs-note-text">Scoring, speech quality, content and sentiment are computed from the transcript when you end the session.</p>
        </section>
      </div>

      <ConfirmDialog open={confirmEnd} title="End this session?" confirmLabel={textTurns.length ? 'End & Evaluate' : 'End Session'} busy={busy}
        onCancel={() => setConfirmEnd(false)} onConfirm={finish}
        message={textTurns.length ? `${textTurns.length} transcript segment(s) will be evaluated and saved, then you’ll be taken to the report.` : 'No transcript text has been entered, so no evaluation can be produced. The session will be saved as a draft.'} />
    </div>
  );
}
