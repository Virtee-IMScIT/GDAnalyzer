import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Eye, Trash2, Search } from 'lucide-react';
import { sessionService } from '../../services/api';
import ConfirmDialog from '../../components/ConfirmDialog';
import { formatDateTime } from '../../utils/format';

const STATUSES = ['all', 'completed', 'active', 'scheduled', 'draft'];

export default function SessionHistory() {
  const navigate = useNavigate();
  const [sessions, setSessions] = useState(null);
  const [error, setError] = useState(null);
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('all');
  const [toDelete, setToDelete] = useState(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError(null);
    sessionService.listSessions().then(setSessions).catch(e => { setError(e.message); setSessions([]); });
  }, []);
  useEffect(load, [load]);

  const rows = useMemo(() => {
    const t = q.trim().toLowerCase();
    return (sessions || []).filter(s => (status === 'all' || s.status === status) && (!t || `${s.title} ${s.topic}`.toLowerCase().includes(t)));
  }, [sessions, q, status]);

  const remove = async () => {
    setBusy(true);
    try { await sessionService.deleteSession(toDelete.id); setToDelete(null); load(); }
    catch (e) { setError(e.message); setToDelete(null); } finally { setBusy(false); }
  };

  if (!sessions) return <div className="rs-skeleton" style={{ height: 320 }} aria-busy="true" />;

  return (
    <div>
      <span className="rs-pill">Management</span>
      <h1 className="rs-h1">Session History</h1>
      <p className="rs-sub-h">Browse previous sessions and open their reports.</p>
      {error && <div className="rs-alert" role="alert" style={{ margin: '16px 0' }}><span>{error}</span><button className="rs-btn rs-btn--sm" onClick={load}>Retry</button></div>}

      <section className="rs-card" style={{ marginTop: 20 }}>
        <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginBottom: 14 }}>
          <div className="rs-search" style={{ flex: 1, minWidth: 220, maxWidth: 360 }}><Search size={16} /><input value={q} onChange={e => setQ(e.target.value)} placeholder="Search sessions…" aria-label="Search sessions" /></div>
          <select className="rs-select" style={{ maxWidth: 200 }} value={status} onChange={e => setStatus(e.target.value)} aria-label="Filter by status">
            {STATUSES.map(s => <option key={s} value={s}>{s === 'all' ? 'All statuses' : s[0].toUpperCase() + s.slice(1)}</option>)}
          </select>
        </div>
        {rows.length === 0 ? <div className="rs-empty">{sessions.length === 0 ? 'No sessions yet. Create one to see it here.' : 'No sessions match your filters.'}</div> : (
          <div className="rs-table-wrap"><table className="rs-table">
            <thead><tr><th>#</th><th>Topic</th><th>Date &amp; Time</th><th>Duration</th><th>Participants</th><th>Avg. Score</th><th>Status</th><th>Actions</th></tr></thead>
            <tbody>{rows.map((s, i) => (
              <tr key={s.id}>
                <td>{i + 1}</td><td><strong>{s.title || s.topic}</strong></td><td>{formatDateTime(s.scheduled_time || s.created_at)}</td>
                <td>{s.duration_seconds ? `${Math.round(s.duration_seconds / 60)} min` : '—'}</td>
                <td>{s.participant_count || '—'}</td><td>{s.overall_group_score == null ? '—' : `${s.overall_group_score} / 100`}</td>
                <td><span className={`rs-status ${s.status}`}>{s.status}</span></td>
                <td className="rs-actions">
                  <button className="rs-icon-btn" aria-label={`View report for ${s.title}`} onClick={() => navigate(`/results/individual?session_id=${s.id}`)}><Eye size={17} color="#2F6BFF" /></button>
                  <button className="rs-icon-btn" aria-label={`Delete ${s.title}`} onClick={() => setToDelete(s)}><Trash2 size={16} color="#E5484D" /></button>
                </td>
              </tr>))}</tbody>
          </table></div>
        )}
      </section>
      <ConfirmDialog open={!!toDelete} title="Delete session?" busy={busy} onCancel={() => setToDelete(null)} onConfirm={remove}
        message={`“${toDelete?.title || 'This session'}” and all its evaluation results and reports will be permanently deleted.`} />
    </div>
  );
}
