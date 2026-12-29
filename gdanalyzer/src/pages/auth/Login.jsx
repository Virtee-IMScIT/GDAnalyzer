import React, { useState } from 'react';
import { NavLink, useNavigate, useLocation } from 'react-router-dom';
import { Mail, Lock, ArrowRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { AuthTabs, Field, ErrorBox, OkBox } from '../../components/AuthBits';

export default function Login() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [remember, setRemember] = useState(true);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const expired = new URLSearchParams(location.search).get('expired');
  const from = typeof location.state?.from === 'string' ? location.state.from : '/dashboard';

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    if (!/^\S+@\S+\.\S+$/.test(email)) { setError('Please enter a valid email address.'); return; }
    if (!password) { setError('Please enter your password.'); return; }
    setBusy(true);
    try {
      await login(email.trim(), password, remember);
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message || 'Login failed. Please check your credentials.');
    } finally { setBusy(false); }
  };

  return (
    <div>
      <h2 className="ra-title">Welcome Back</h2>
      <p className="ra-subtitle">Sign in to your account to continue</p>
      <AuthTabs />
      <OkBox>{expired ? 'Your session expired. Please sign in again.' : ''}</OkBox>
      <ErrorBox>{error}</ErrorBox>
      <form onSubmit={submit} noValidate>
        <Field id="email" label="Email Address" icon={Mail} type="email" value={email} onChange={setEmail} placeholder="Enter your email address" autoComplete="email" />
        <Field id="password" label="Password" icon={Lock} type="password" value={password} onChange={setPassword} placeholder="Enter your password" autoComplete="current-password" />
        <div className="ra-row">
          <label><input type="checkbox" checked={remember} onChange={e => setRemember(e.target.checked)} /> Remember me</label>
          <NavLink to="/forgot-password">Forgot Password?</NavLink>
        </div>
        <button type="submit" className="rs-btn rs-btn--primary ra-submit" disabled={busy}>
          <ArrowRight size={18} /> {busy ? 'Signing in…' : 'Login'}
        </button>
      </form>
      <div className="ra-foot">Don&rsquo;t have an account?<NavLink to="/register">Register Now</NavLink></div>
    </div>
  );
}
