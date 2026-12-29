import React, { useState } from 'react';
import { Mail, User, Building2, Lock, ShieldCheck, CalendarDays } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { authService } from '../../services/api';
import { Field, ErrorBox, OkBox } from '../../components/AuthBits';

export default function Profile() {
  const { user, updateProfile } = useAuth();
  const [form, setForm] = useState({ name: user?.name || '', email: user?.email || '', organization: user?.organization || '' });
  const [pw, setPw] = useState({ current: '', next: '', confirm: '' });
  const [pMsg, setPMsg] = useState({ ok: '', err: '' });
  const [wMsg, setWMsg] = useState({ ok: '', err: '' });
  const [busy, setBusy] = useState(null);

  const saveProfile = async (e) => {
    e.preventDefault(); setPMsg({ ok: '', err: '' });
    if (form.name.trim().length < 2) return setPMsg({ ok: '', err: 'Name must be at least 2 characters.' });
    if (!/^\S+@\S+\.\S+$/.test(form.email)) return setPMsg({ ok: '', err: 'Please enter a valid email address.' });
    setBusy('profile');
    try { await updateProfile({ name: form.name.trim(), email: form.email.trim(), organization: form.organization.trim() }); setPMsg({ ok: 'Profile updated.', err: '' }); }
    catch (err) { setPMsg({ ok: '', err: err.message }); } finally { setBusy(null); }
  };

  const savePassword = async (e) => {
    e.preventDefault(); setWMsg({ ok: '', err: '' });
    if (pw.next.length < 8) return setWMsg({ ok: '', err: 'New password must be at least 8 characters long.' });
    if (pw.next !== pw.confirm) return setWMsg({ ok: '', err: 'New passwords do not match.' });
    setBusy('pw');
    try { await authService.changePassword(pw.current, pw.next); setPw({ current: '', next: '', confirm: '' }); setWMsg({ ok: 'Password changed.', err: '' }); }
    catch (err) { setWMsg({ ok: '', err: err.message }); } finally { setBusy(null); }
  };

  const since = user?.created_at ? new Date(user.created_at).toLocaleDateString('en-US', { month: 'short', day: '2-digit', year: 'numeric' }) : '—';
  const set = (k) => (v) => setForm(f => ({ ...f, [k]: v }));

  return (
    <div>
      <span className="rs-pill">Management</span>
      <h1 className="rs-h1">Profile</h1>
      <p className="rs-sub-h">Your account information and security.</p>

      <div className="rs-live-grid" style={{ marginTop: 20 }}>
        <section className="rs-card">
          <h2 className="rs-card-title">User Information</h2>
          <ErrorBox>{pMsg.err}</ErrorBox><OkBox>{pMsg.ok}</OkBox>
          <form onSubmit={saveProfile} noValidate>
            <Field id="pf-name" label="Full name" icon={User} value={form.name} onChange={set('name')} autoComplete="name" />
            <Field id="pf-email" label="Email address" icon={Mail} type="email" value={form.email} onChange={set('email')} autoComplete="email" />
            <Field id="pf-org" label="Organization" icon={Building2} required={false} value={form.organization} onChange={set('organization')} autoComplete="organization" />
            <button className="rs-btn rs-btn--primary" disabled={busy === 'profile'}>{busy === 'profile' ? 'Saving…' : 'Save Changes'}</button>
          </form>
        </section>

        <div className="rs-grid">
          <section className="rs-card">
            <h2 className="rs-card-title">Account</h2>
            <ul className="rs-modules">
              <li><span><ShieldCheck size={14} style={{ verticalAlign: -2 }} /> Role</span><b style={{ textTransform: 'capitalize' }}>{(user?.role || 'evaluator').replace(/_/g, ' ')}</b></li>
              <li><span><CalendarDays size={14} style={{ verticalAlign: -2 }} /> Member since</span><b>{since}</b></li>
            </ul>
          </section>
          <section className="rs-card">
            <h2 className="rs-card-title">Change Password</h2>
            <ErrorBox>{wMsg.err}</ErrorBox><OkBox>{wMsg.ok}</OkBox>
            <form onSubmit={savePassword} noValidate>
              <Field id="pw-cur" label="Current password" icon={Lock} type="password" value={pw.current} onChange={v => setPw(p => ({ ...p, current: v }))} autoComplete="current-password" />
              <Field id="pw-new" label="New password" icon={Lock} type="password" value={pw.next} onChange={v => setPw(p => ({ ...p, next: v }))} autoComplete="new-password" />
              <Field id="pw-new2" label="Confirm new password" icon={Lock} type="password" value={pw.confirm} onChange={v => setPw(p => ({ ...p, confirm: v }))} autoComplete="new-password" />
              <button className="rs-btn rs-btn--primary" disabled={busy === 'pw'}>{busy === 'pw' ? 'Updating…' : 'Update Password'}</button>
            </form>
          </section>
        </div>
      </div>
    </div>
  );
}
