import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { Mail, Lock, User, Building2, UserPlus } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { AuthTabs, Field, ErrorBox } from '../../components/AuthBits';

export default function Register() {
  const [f, setF] = useState({ name: '', email: '', organization: '', password: '', confirm: '' });
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const { register } = useAuth();
  const navigate = useNavigate();
  const set = (k) => (v) => setF(p => ({ ...p, [k]: v }));

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    if (f.name.trim().length < 2) return setError('Please enter your full name.');
    if (!/^\S+@\S+\.\S+$/.test(f.email)) return setError('Please enter a valid email address.');
    if (f.password.length < 8) return setError('Password must be at least 8 characters long.');
    if (f.password !== f.confirm) return setError('Passwords do not match.');
    if (!consent) return setError('Please confirm consent for evaluation and local data processing.');
    setBusy(true);
    try {
      await register(f.name.trim(), f.email.trim(), f.password, f.organization.trim() || 'Independent');
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Registration failed. Please check your details.');
    } finally { setBusy(false); }
  };

  return (
    <div>
      <h2 className="ra-title">Create Account</h2>
      <p className="ra-subtitle">Register to manage group discussions</p>
      <AuthTabs />
      <ErrorBox>{error}</ErrorBox>
      <form onSubmit={submit} noValidate>
        <Field id="name" label="Full Name" icon={User} value={f.name} onChange={set('name')} placeholder="Enter your full name" autoComplete="name" />
        <Field id="email" label="Email Address" icon={Mail} type="email" value={f.email} onChange={set('email')} placeholder="Enter your email address" autoComplete="email" />
        <Field id="org" label="Organization (optional)" icon={Building2} value={f.organization} onChange={set('organization')} placeholder="Institution or company" required={false} autoComplete="organization" />
        <Field id="pw" label="Password" icon={Lock} type="password" value={f.password} onChange={set('password')} placeholder="At least 8 characters" autoComplete="new-password" />
        <Field id="pw2" label="Confirm Password" icon={Lock} type="password" value={f.confirm} onChange={set('confirm')} placeholder="Re-enter your password" autoComplete="new-password" />
        <div className="ra-row"><label><input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} /> I consent to evaluation and local processing of discussion data</label></div>
        <button type="submit" className="rs-btn rs-btn--primary ra-submit" disabled={busy}><UserPlus size={18} /> {busy ? 'Creating account…' : 'Create Account'}</button>
      </form>
      <div className="ra-foot">Already have an account?<NavLink to="/login">Login</NavLink></div>
    </div>
  );
}
