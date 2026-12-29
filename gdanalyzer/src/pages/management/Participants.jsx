import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Eye, Pencil, Trash2, Plus, Search } from 'lucide-react';
import { participantService, historyService } from '../../services/api';
import Modal from '../../components/Modal';
import ConfirmDialog from '../../components/ConfirmDialog';
import { Field, ErrorBox } from '../../components/AuthBits';
import { formatDateTime } from '../../utils/format';

const EMPTY = { name: '', email: '', student_id: '', department: '', notes: '' };

export default function Participants() {
  const [list, setList] = useState(null);
  const [error, setError] = useState(null);
  const [q, setQ] = useState('');
  const [form, setForm] = useState(null);        // null = closed; object = add/edit
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [toDelete, setToDelete] = useState(null);
  const [history, setHistory] = useState(null);  // { person, rows }

  const load = useCallback(() => {
    setError(null);
    participantService.listParticipants().then(setList).catch(e => { setError(e.message); setList([]); });
  }, []);
  useEffect(load, [load]);

  const rows = useMemo(() => {
    const t = q.trim().toLowerCase();
    return (list || []).filter(p => !t || [p.name, p.email, p.department, p.student_id].some(v => (v || '').toLowerCase().includes(t)));
  }, [list, q]);

  const save = async () => {
    setFormError('');
    if ((form.name || '').trim().length < 2) return setFormError('Name must be at least 2 characters.');
    if (form.email && !/^\S+@\S+\.\S+$/.test(form.email)) return setFormError('Please enter a valid email address.');
    setSaving(true);
    try {
      const body = Object.fromEntries(Object.entries(form).filter(([k]) => k in EMPTY).map(([k, v]) => [k, typeof v === 'string' ? v.trim() : v]));
      if (form.id) await participantService.updateParticipant(form.id, body); else await participantService.createParticipant(body);
      setForm(null); load();
    } catch (e) { setFormError(e.message); } finally { setSaving(false); }
  };

  const remove = async () => {
    setSaving(true);
    try { await participantService.deleteParticipant(toDelete.id); setToDelete(null); load(); }
    catch (e) { setError(e.message); setToDelete(null); } finally { setSaving(false); }
  };

  const openHistory = async (p) => {
    setHistory({ person: p, rows: null });
    try { setHistory({ person: p, rows: await historyService.getParticipantHistory(p.name) }); }
    catch (e) { setHistory({ person: p, rows: [], error: e.message }); }
  };

  const set = (k) => (v) => setForm(f => ({ ...f, [k]: v }));
  if (!list) return <div className="rs-skeleton" style={{ height: 320 }} aria-busy="true" />;

  return (
    <div>
      <div className="rs-dash-head">
        <div><span className="rs-pill">Management</span><h1 className="rs-h1">Participants</h1><p className="rs-sub-h">Add, edit and review the people you evaluate.</p></div>
        <button className="rs-btn rs-btn--primary" onClick={() => { setForm({ ...EMPTY }); setFormError(''); }}><Plus size={17} /> Add Participant</button>
      </div>
      {error && <div className="rs-alert" role="alert" style={{ marginBottom: 16 }}><span>{error}</span><button className="rs-btn rs-btn--sm" onClick={load}>Retry</button></div>}

      <section className="rs-card">
        <div className="rs-search" style={{ maxWidth: 360, marginBottom: 14 }}><Search size={16} /><input value={q} onChange={e => setQ(e.target.value)} placeholder="Search participants…" aria-label="Search participants" /></div>
        {rows.length === 0 ? (
          <div className="rs-empty">{list.length === 0 ? 'No participants yet. Add your first participant to get started.' : 'No participants match your search.'}</div>
        ) : (
          <div className="rs-table-wrap"><table className="rs-table">
            <thead><tr><th>#</th><th>Name</th><th>Email</th><th>Department</th><th>Sessions</th><th>Avg. Score</th><th>Actions</th></tr></thead>
            <tbody>{rows.map((p, i) => (
              <tr key={p.id}>
                <td>{i + 1}</td><td><strong>{p.name}</strong>{p.student_id && <small style={{ display: 'block', color: 'var(--rs-muted)' }}>{p.student_id}</small>}</td>
                <td>{p.email || '—'}</td><td>{p.department || '—'}</td><td>{p.total_sessions || 0}</td><td>{p.avg_score == null || !p.total_sessions ? '—' : `${p.avg_score} / 100`}</td>
                <td className="rs-actions">
                  <button className="rs-icon-btn" aria-label={`View history for ${p.name}`} onClick={() => openHistory(p)}><Eye size={17} color="#2F6BFF" /></button>
                  <button className="rs-icon-btn" aria-label={`Edit ${p.name}`} onClick={() => { setForm({ ...p }); setFormError(''); }}><Pencil size={16} color="#2F6BFF" /></button>
                  <button className="rs-icon-btn" aria-label={`Delete ${p.name}`} onClick={() => setToDelete(p)}><Trash2 size={16} color="#E5484D" /></button>
                </td>
              </tr>))}</tbody>
          </table></div>
        )}
      </section>

      <Modal isOpen={!!form} onClose={() => setForm(null)} title={form?.id ? 'Edit Participant' : 'Add Participant'}
        footer={<><button className="rs-btn" onClick={() => setForm(null)}>Cancel</button><button className="rs-btn rs-btn--primary" onClick={save} disabled={saving}>{saving ? 'Saving…' : 'Save'}</button></>}>
        {form && <>
          <ErrorBox>{formError}</ErrorBox>
          <Field id="p-name" label="Full name" value={form.name || ''} onChange={set('name')} placeholder="e.g. Ananya Sharma" />
          <Field id="p-email" label="Email" type="email" required={false} value={form.email || ''} onChange={set('email')} placeholder="name@example.com" />
          <Field id="p-id" label="Student / employee ID" required={false} value={form.student_id || ''} onChange={set('student_id')} />
          <Field id="p-dept" label="Department" required={false} value={form.department || ''} onChange={set('department')} />
          <Field id="p-notes" label="Notes" required={false} value={form.notes || ''} onChange={set('notes')} />
        </>}
      </Modal>

      <ConfirmDialog open={!!toDelete} title="Delete participant?" busy={saving} onCancel={() => setToDelete(null)} onConfirm={remove}
        message={`This permanently removes ${toDelete?.name || 'this participant'}. Past evaluation reports are kept.`} />

      <Modal isOpen={!!history} onClose={() => setHistory(null)} title={`History — ${history?.person?.name || ''}`} maxWidth="680px">
        {history && (history.rows === null ? <div className="rs-skeleton" style={{ height: 80 }} /> : history.rows.length === 0
          ? <div className="rs-empty">No evaluated sessions yet for this participant name.</div>
          : <div className="rs-table-wrap"><table className="rs-table"><thead><tr><th>Session</th><th>Date</th><th>Overall</th></tr></thead>
              <tbody>{history.rows.map((r, i) => <tr key={i}><td>{r.session_title || r.session_topic}</td><td>{formatDateTime(r.created_at)}</td><td>{r.overall_score == null ? '—' : Number(r.overall_score).toFixed(1)}</td></tr>)}</tbody></table></div>)}
      </Modal>
    </div>
  );
}
