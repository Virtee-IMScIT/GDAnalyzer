import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { Mail, Lock, KeyRound, Send } from 'lucide-react';
import { authService } from '../../services/api';
import { AuthTabs, Field, ErrorBox, OkBox } from '../../components/AuthBits';

export default function ForgotPassword() {
  const [step, setStep] = useState(1);
  const [email, setEmail] = useState('');
  const [code, setCode] = useState('');
  const [pw, setPw] = useState('');
  const [msg, setMsg] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const requestCode = async (e) => {
    e.preventDefault(); setError(''); setMsg(''); setBusy(true);
    try {
      const res = await authService.forgotPassword(email.trim());
      setMsg(res.message || 'If an account exists, a recovery code has been issued.');
      if (res.recovery_code) setCode(res.recovery_code); // only present in local (dev) mode
      setStep(2);
    } catch (err) { setError(err.message || 'Could not request a recovery code.'); }
    finally { setBusy(false); }
  };

  const reset = async (e) => {
    e.preventDefault(); setError(''); setMsg('');
    if (pw.length < 8) return setError('New password must be at least 8 characters long.');
    setBusy(true);
    try {
      const res = await authService.resetPassword(email.trim(), code.trim(), pw);
      setMsg(res.message || 'Password reset successfully.');
      setStep(3);
    } catch (err) { setError(err.message || 'Could not reset the password.'); }
    finally { setBusy(false); }
  };

  return (
    <div>
      <h2 className="ra-title">Reset Password</h2>
      <p className="ra-subtitle">{step === 1 ? 'Enter your registered email to get a recovery code' : step === 2 ? 'Enter the 6-digit code and choose a new password' : 'You can now sign in'}</p>
      <AuthTabs />
      <ErrorBox>{error}</ErrorBox>
      <OkBox>{msg}</OkBox>
      {step === 1 && (
        <form onSubmit={requestCode} noValidate>
          <Field id="email" label="Email Address" icon={Mail} type="email" value={email} onChange={setEmail} placeholder="Enter your email address" autoComplete="email" />
          <button className="rs-btn rs-btn--primary ra-submit" disabled={busy}><Send size={17} /> {busy ? 'Sending…' : 'Get Recovery Code'}</button>
        </form>
      )}
      {step === 2 && (
        <form onSubmit={reset} noValidate>
          <Field id="code" label="Recovery Code" icon={KeyRound} value={code} onChange={setCode} placeholder="6-digit code" />
          <Field id="npw" label="New Password" icon={Lock} type="password" value={pw} onChange={setPw} placeholder="At least 8 characters" autoComplete="new-password" />
          <button className="rs-btn rs-btn--primary ra-submit" disabled={busy}>{busy ? 'Resetting…' : 'Reset Password'}</button>
        </form>
      )}
      {step === 3 && <NavLink to="/login" className="rs-btn rs-btn--primary ra-submit">Go to Login</NavLink>}
      <div className="ra-foot">Remembered it?<NavLink to="/login">Back to Login</NavLink></div>
    </div>
  );
}
