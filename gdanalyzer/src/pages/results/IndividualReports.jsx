import React, { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { FileText, FileSpreadsheet, FileDown, CheckCircle2, AlertCircle } from 'lucide-react';
import { sessionService, reportService, downloadSessionReport } from '../../services/api';
import { formatDateTime } from '../../utils/format';

const num = (v, d = 0) => (typeof v === 'number' && Number.isFinite(v) ? v.toFixed(d) : null);

function Unavailable({ children }) { return <span className="rs-na">{children || 'Not available'}</span>; }

function ScoreCard({ label, weight, value }) {
  const v = num(value, 0);
  return (
    <div className="rs-card">
      <div className="rs-kpi-label">{label} {weight && <small style={{ color: 'var(--rs-muted)' }}>({weight})</small>}</div>
      <div className="rs-kpi-value">{v ?? '—'}{v && <small> pts</small>}</div>
      <span className="rs-bar"><i style={{ width: `${Math.min(100, Number(value) || 0)}%`, background: '#2F6BFF' }} /></span>
    </div>
  );
}

export default function IndividualReports() {
  const [params, setParams] = useSearchParams();
  const [sessions, setSessions] = useState(null);
  const [reports, setReports] = useState([]);
  const [who, setWho] = useState(null);
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(null);

  useEffect(() => {
    Promise.all([sessionService.listSessions(), reportService.listReports()]).then(([s, r]) => {
      const done = new Set(r.map(x => x.session_id));
      setSessions(s.filter(x => done.has(x.id))); setReports(r);
    }).catch(e => { setError(e.message); setSessions([]); });
  }, []);

  const sid = params.get('session_id') || (sessions?.[0] ? String(sessions[0].id) : '');
  const rows = useMemo(() => reports.filter(r => String(r.session_id) === sid), [reports, sid]);
  const report = rows.find(r => r.speaker_label === who) || rows[0];
  const session = sessions?.find(s => String(s.id) === sid);

  const download = async (kind) => {
    setBusy(kind); setError(null);
    try { await downloadSessionReport(sid, kind); } catch (e) { setError(e.message); } finally { setBusy(null); }
  };

  if (error && !sessions?.length && !reports.length) return <div className="rs-alert" role="alert">{error}</div>;
  if (!sessions) return <div className="rs-skeleton" style={{ height: 320 }} aria-busy="true" />;

  const speech = report?.metrics?.speech || {};
  const tone = report?.metrics?.tone;
  const strengths = (report?.feedback || []).filter(f => f.type === 'strength');
  const growth = (report?.feedback || []).filter(f => f.type !== 'strength');
  const used = speech.time?.used_seconds, alloc = speech.time?.allocated_seconds;

  return (
    <div>
      <span className="rs-pill">Results</span>
      <h1 className="rs-h1">Individual Reports</h1>
      <p className="rs-sub-h">Detailed, evidence-linked feedback for each evaluated participant.</p>
      {error && <div className="rs-alert" role="alert" style={{ marginTop: 16 }}>{error}</div>}

      {sessions.length === 0 ? (
        <div className="rs-card rs-empty" style={{ marginTop: 20 }}>No evaluated sessions yet. <Link to="/evaluation/live">Run a live session</Link> or open <Link to="/evaluation/scoring">Scoring &amp; Report</Link>.</div>
      ) : (
        <>
          <section className="rs-card" style={{ marginTop: 20, display: 'flex', gap: 14, flexWrap: 'wrap', alignItems: 'center' }}>
            <select className="rs-select" style={{ flex: 1, minWidth: 220 }} aria-label="Session" value={sid} onChange={e => { setParams({ session_id: e.target.value }); setWho(null); }}>
              {sessions.map(s => <option key={s.id} value={s.id}>{s.title || s.topic} — {formatDateTime(s.scheduled_time || s.created_at)}</option>)}
            </select>
            {['pdf', 'xlsx', 'csv'].map(k => (
              <button key={k} className="rs-btn rs-btn--sm" disabled={busy !== null} onClick={() => download(k)}>
                {k === 'pdf' ? <FileText size={14} /> : k === 'xlsx' ? <FileSpreadsheet size={14} /> : <FileDown size={14} />} {busy === k ? 'Preparing…' : k.toUpperCase()}
              </button>))}
          </section>

          <div className="rs-chips" role="tablist" aria-label="Participants">
            {rows.map(r => (
              <button key={r.id} role="tab" aria-selected={r.id === report?.id} className={`rs-chip ${r.id === report?.id ? 'on' : ''}`} style={{ '--c': '#2F6BFF' }} onClick={() => setWho(r.speaker_label)}>
                {r.speaker_label} · {num(r.overall_score, 0) ?? '—'}
              </button>))}
          </div>

          {report && (
            <>
              <section className="rs-card rs-report-head">
                <span className="rs-avatar" style={{ width: 64, height: 64, fontSize: 26 }}>{report.speaker_label.charAt(0).toUpperCase()}</span>
                <div style={{ flex: 1 }}>
                  <span className="rs-pill">Participant Report</span>
                  <h2 style={{ margin: '6px 0 2px', fontSize: 26, color: 'var(--rs-navy)' }}>{report.speaker_label}</h2>
                  <div className="rs-sub-h" style={{ fontSize: 13.5 }}>{session?.title} · {report.session_topic}{report.department ? ` · ${report.department}` : ''}</div>
                </div>
                <div style={{ textAlign: 'right' }}><div className="rs-score-big">{num(report.overall_score, 0) ?? '—'}</div><small className="rs-sub-h">PRACTICE SCORE / 100</small></div>
              </section>

              <div className="rs-grid rs-kpis" style={{ marginTop: 20 }}>
                <ScoreCard label="Topic Relevance" weight="40%" value={report.relevance_score} />
                <ScoreCard label="Participation" weight="30%" value={report.participation_score} />
                <ScoreCard label="Reasoning Structure" weight="20%" value={report.structure_score} />
                <ScoreCard label="Initiative" weight="10%" value={report.initiative_score} />
              </div>

              <div className="rs-live-grid" style={{ marginTop: 20 }}>
                <section className="rs-card">
                  <h2 className="rs-card-title">Strengths &amp; Growth Areas</h2>
                  {strengths.length === 0 && growth.length === 0 && <div className="rs-empty">No feedback was generated.</div>}
                  {[...strengths.map(f => ({ ...f, k: 's' })), ...growth.map(f => ({ ...f, k: 'g' }))].map((f, i) => (
                    <div key={i} className={`rs-fb ${f.k}`}>
                      {f.k === 's' ? <CheckCircle2 size={18} color="#0E9F6E" /> : <AlertCircle size={18} color="#B7791F" />}
                      <div><strong>{f.message}</strong>{f.evidence && <small>Evidence: {f.evidence}</small>}</div>
                    </div>))}
                </section>

                <section className="rs-card">
                  <h2 className="rs-card-title">Speech &amp; Delivery</h2>
                  <ul className="rs-modules">
                    <li><span>Speaking time</span><b>{used != null ? `${Math.round(used)}s of ${Math.round(alloc)}s` : <Unavailable />}</b></li>
                    <li><span>Timing basis</span><b>{speech.timing_basis || <Unavailable />}</b></li>
                    <li><span>Speaking pace</span><b>{num(speech.wpm) ? `${num(speech.wpm)} WPM` : <Unavailable>Unavailable (needs audio timing)</Unavailable>}</b></li>
                    <li><span>Fluency</span><b>{num(speech.fluency?.score) ? `${num(speech.fluency.score)} / 100` : <Unavailable>{speech.fluency?.note || 'Not available'}</Unavailable>}</b></li>
                    <li><span>Filler words</span><b>{speech.fillers ? `${speech.fillers.count}` : <Unavailable />}</b></li>
                    <li><span>Pauses</span><b>{speech.pauses?.available ? 'Measured' : <Unavailable>Unavailable (needs audio timing)</Unavailable>}</b></li>
                    <li><span>Contribution novelty</span><b>{num(report.contribution_novelty_score) ? `${num(report.contribution_novelty_score)}%` : <Unavailable />}</b></li>
                    <li><span>Text tone</span><b>{tone && tone.n ? `+${num(tone.Positive)}% / ${num(tone.Neutral)}% / −${num(tone.Negative)}%` : <Unavailable />}</b></li>
                    <li><span>Facial expression</span><b><Unavailable>No video evaluated</Unavailable></b></li>
                    <li><span>Body language</span><b><Unavailable>No video evaluated</Unavailable></b></li>
                  </ul>
                  <p className="rs-note-text">Scores are practice indicators, not validated assessments. Values marked “Not available” could not be measured from the supplied input.</p>
                </section>
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
