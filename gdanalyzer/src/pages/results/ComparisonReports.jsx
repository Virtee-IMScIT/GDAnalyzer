import React, { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, RadarChart, PolarGrid, PolarAngleAxis, Radar } from 'recharts';
import { sessionService, reportService } from '../../services/api';
import { formatDateTime } from '../../utils/format';

const CRITERIA = [
  ['overall_score', 'Overall'], ['relevance_score', 'Relevance'], ['participation_score', 'Participation'],
  ['structure_score', 'Structure'], ['initiative_score', 'Initiative'], ['speech_quality_score', 'Speech Quality'],
];
const COLORS = ['#2F6BFF', '#8B5CF6', '#14B8A6', '#F59E0B', '#EC4899', '#64748B'];

export default function ComparisonReports() {
  const [sessions, setSessions] = useState(null);
  const [reports, setReports] = useState([]);
  const [sid, setSid] = useState('');
  const [picked, setPicked] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([sessionService.listSessions(), reportService.listReports()]).then(([list, all]) => {
      const done = new Set(all.map(r => r.session_id));
      const withEval = list.filter(s => done.has(s.id));
      setSessions(withEval); setReports(all);
      const pre = new URLSearchParams(location.search).get('session_id');
      const first = withEval.find(s => String(s.id) === pre) || withEval[0];
      if (first) setSid(String(first.id));
    }).catch(e => { setError(e.message); setSessions([]); });
  }, []);

  const rows = useMemo(() => reports.filter(r => String(r.session_id) === sid), [reports, sid]);
  useEffect(() => setPicked(rows.map(r => r.speaker_label)), [rows]);
  const shown = rows.filter(r => picked.includes(r.speaker_label));

  if (error) return <div className="rs-alert" role="alert">{error}</div>;
  if (!sessions) return <div className="rs-skeleton" style={{ height: 300 }} aria-busy="true" />;

  const barData = CRITERIA.map(([k, label]) => ({ criterion: label, ...Object.fromEntries(shown.map(r => [r.speaker_label, Math.round((r[k] ?? 0) * 10) / 10])) }));
  const toggle = (n) => setPicked(p => p.includes(n) ? p.filter(x => x !== n) : [...p, n]);
  const notes = (r, type) => (r.feedback || []).filter(f => f.type === type).map(f => f.message);

  return (
    <div>
      <span className="rs-pill">Results</span>
      <h1 className="rs-h1">Comparison Reports</h1>
      <p className="rs-sub-h">Compare participants from an evaluated session across scoring criteria.</p>

      {sessions.length === 0 ? (
        <div className="rs-card rs-empty" style={{ marginTop: 20 }}>No evaluated sessions yet. <Link to="/evaluation/live">Run an evaluation</Link> to compare participants.</div>
      ) : (
        <>
          <section className="rs-card" style={{ marginTop: 20 }}>
            <label htmlFor="cmp-session" className="rs-sub-h" style={{ display: 'block', marginBottom: 6 }}>Session</label>
            <select id="cmp-session" className="rs-select" value={sid} onChange={e => setSid(e.target.value)}>
              {sessions.map(s => <option key={s.id} value={s.id}>{s.title || s.topic} — {formatDateTime(s.scheduled_time || s.created_at)}</option>)}
            </select>
            <div className="rs-chips" role="group" aria-label="Participants to compare">
              {rows.map((r, i) => (
                <label key={r.id} className={`rs-chip ${picked.includes(r.speaker_label) ? 'on' : ''}`} style={{ '--c': COLORS[i % COLORS.length] }}>
                  <input type="checkbox" checked={picked.includes(r.speaker_label)} onChange={() => toggle(r.speaker_label)} />{r.speaker_label}
                </label>
              ))}
            </div>
          </section>

          {shown.length === 0 ? <div className="rs-card rs-empty" style={{ marginTop: 20 }}>Select at least one participant.</div> : (
            <>
              <div className="rs-dash-charts" style={{ marginTop: 20 }}>
                <section className="rs-card"><h2 className="rs-card-title">Criteria Comparison</h2>
                  <div style={{ height: 300 }}><ResponsiveContainer><BarChart data={barData} margin={{ left: -16 }}>
                    <CartesianGrid stroke="#EEF2FA" vertical={false} /><XAxis dataKey="criterion" tick={{ fontSize: 11 }} /><YAxis domain={[0, 100]} tick={{ fontSize: 11 }} /><Tooltip /><Legend />
                    {shown.map(r => <Bar key={r.id} dataKey={r.speaker_label} fill={COLORS[rows.indexOf(r) % COLORS.length]} radius={[4, 4, 0, 0]} />)}
                  </BarChart></ResponsiveContainer></div></section>
                <section className="rs-card"><h2 className="rs-card-title">Performance Radar</h2>
                  <div style={{ height: 300 }}><ResponsiveContainer><RadarChart data={barData}>
                    <PolarGrid /><PolarAngleAxis dataKey="criterion" tick={{ fontSize: 11 }} />
                    {shown.map(r => <Radar key={r.id} name={r.speaker_label} dataKey={r.speaker_label} stroke={COLORS[rows.indexOf(r) % COLORS.length]} fill={COLORS[rows.indexOf(r) % COLORS.length]} fillOpacity={0.15} />)}
                    <Legend /><Tooltip /></RadarChart></ResponsiveContainer></div></section>
              </div>

              <section className="rs-card" style={{ marginTop: 20 }}><h2 className="rs-card-title">Scores</h2>
                <div className="rs-table-wrap"><table className="rs-table"><thead><tr><th>Participant</th>{CRITERIA.map(([, l]) => <th key={l}>{l}</th>)}</tr></thead>
                  <tbody>{shown.map(r => <tr key={r.id}><td><strong>{r.speaker_label}</strong></td>{CRITERIA.map(([k]) => <td key={k}>{r[k] == null ? '—' : Number(r[k]).toFixed(1)}</td>)}</tr>)}</tbody></table></div>
              </section>

              <div className="rs-grid rs-export-grid" style={{ marginTop: 20 }}>
                {shown.map(r => (
                  <section key={r.id} className="rs-card"><h2 className="rs-card-title">{r.speaker_label}</h2>
                    <strong style={{ color: '#0E9F6E', fontSize: 13 }}>Strengths</strong>
                    {notes(r, 'strength').length ? <ul className="rs-notes">{notes(r, 'strength').map((m, i) => <li key={i}>{m}</li>)}</ul> : <p className="rs-sub-h" style={{ fontSize: 13 }}>None recorded.</p>}
                    <strong style={{ color: '#E5484D', fontSize: 13 }}>To improve</strong>
                    {notes(r, 'improve').length ? <ul className="rs-notes">{notes(r, 'improve').map((m, i) => <li key={i}>{m}</li>)}</ul> : <p className="rs-sub-h" style={{ fontSize: 13 }}>None recorded.</p>}
                  </section>
                ))}
              </div>
            </>
          )}
        </>
      )}
    </div>
  );
}
