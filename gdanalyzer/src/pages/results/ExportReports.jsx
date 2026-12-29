import React, { useEffect, useState } from 'react';
import { FileText, FileSpreadsheet, FileDown, Loader2 } from 'lucide-react';
import { sessionService, reportService, downloadSessionReport } from '../../services/api';
import { formatDateTime } from '../../utils/format';

const FORMATS = [
  { kind: 'pdf', title: 'Export PDF', sub: 'Professional Report', Icon: FileText, color: '#E5484D' },
  { kind: 'xlsx', title: 'Export Excel', sub: 'Data Analysis', Icon: FileSpreadsheet, color: '#0E9F6E' },
  { kind: 'csv', title: 'Export CSV', sub: 'Raw Data', Icon: FileDown, color: '#2F6BFF' },
];

export default function ExportReports() {
  const [sessions, setSessions] = useState(null);
  const [evaluated, setEvaluated] = useState(new Set());
  const [sid, setSid] = useState('');
  const [busy, setBusy] = useState(null);
  const [msg, setMsg] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([sessionService.listSessions(), reportService.listReports()])
      .then(([list, reports]) => {
        const done = new Set(reports.map(r => r.session_id));
        setSessions(list); setEvaluated(done);
        const preferred = new URLSearchParams(location.search).get('session_id');
        const first = list.find(s => String(s.id) === preferred) || list.find(s => done.has(s.id)) || list[0];
        if (first) setSid(String(first.id));
      })
      .catch(e => { setError(e.message); setSessions([]); });
  }, []);

  const run = async (kind) => {
    setBusy(kind); setMsg(null); setError(null);
    try { await downloadSessionReport(sid, kind); setMsg(`${kind.toUpperCase()} report downloaded.`); }
    catch (e) { setError(e.message); }
    finally { setBusy(null); }
  };

  if (!sessions) return <div className="rs-skeleton" style={{ height: 300 }} aria-busy="true" />;
  const canExport = sid && evaluated.has(Number(sid));

  return (
    <div>
      <span className="rs-pill">Results</span>
      <h1 className="rs-h1">Export Reports</h1>
      <p className="rs-sub-h">Download evaluation reports generated from your stored results.</p>

      <section className="rs-card" style={{ marginTop: 20 }}>
        <h2 className="rs-card-title">Choose a session</h2>
        {sessions.length === 0 ? <div className="rs-empty">No sessions yet. Create and evaluate a session to export reports.</div> : (
          <>
            <label htmlFor="exp-session" className="rs-sub-h" style={{ display: 'block', marginBottom: 6 }}>Session</label>
            <select id="exp-session" className="rs-select" value={sid} onChange={e => { setSid(e.target.value); setMsg(null); setError(null); }}>
              {sessions.map(s => <option key={s.id} value={s.id}>{s.title || s.topic} — {formatDateTime(s.scheduled_time || s.created_at)}{evaluated.has(s.id) ? '' : ' (not evaluated)'}</option>)}
            </select>
            {!canExport && <div className="rs-alert" style={{ marginTop: 14 }}>This session has no evaluation results, so there is nothing to export yet.</div>}
          </>
        )}
      </section>

      <div className="rs-grid rs-export-grid" style={{ marginTop: 20 }}>
        {FORMATS.map(({ kind, title, sub, Icon, color }) => (
          <button key={kind} className="rs-card rs-export" disabled={!canExport || busy !== null} onClick={() => run(kind)} aria-label={title}>
            {busy === kind ? <Loader2 size={30} className="rs-spin" /> : <Icon size={30} color={color} />}
            <strong style={{ color }}>{title}</strong><small>{sub}</small>
          </button>
        ))}
      </div>
      {msg && <div className="ra-ok" role="status" style={{ marginTop: 16 }}>{msg}</div>}
      {error && <div className="ra-error" role="alert" style={{ marginTop: 16 }}>{error}</div>}
    </div>
  );
}
