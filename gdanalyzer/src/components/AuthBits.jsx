import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { Eye, EyeOff, AlertCircle } from 'lucide-react';

export function AuthTabs() {
  const cls = ({ isActive }) => (isActive ? 'is-active' : '');
  return (
    <div className="ra-tabs" role="navigation" aria-label="Authentication">
      <NavLink to="/login" className={cls}>Login</NavLink>
      <NavLink to="/register" className={cls}>Register</NavLink>
      <NavLink to="/forgot-password" className={cls}>Forgot Password</NavLink>
    </div>
  );
}

export function Field({ label, icon: Icon, type = 'text', value, onChange, placeholder, autoComplete, required = true, minLength, id }) {
  const [show, setShow] = useState(false);
  const isPw = type === 'password';
  return (
    <label className="ra-field" htmlFor={id}>
      <span>{label}</span>
      <div className="ra-input">
        {Icon && <Icon size={18} />}
        <input id={id} type={isPw && show ? 'text' : type} value={value} onChange={e => onChange(e.target.value)}
               placeholder={placeholder} autoComplete={autoComplete} required={required} minLength={minLength} />
        {isPw && (
          <button type="button" onClick={() => setShow(s => !s)} aria-label={show ? 'Hide password' : 'Show password'}>
            {show ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        )}
      </div>
    </label>
  );
}

export const ErrorBox = ({ children }) => children ? <div className="ra-error" role="alert"><AlertCircle size={16} />{children}</div> : null;
export const OkBox = ({ children }) => children ? <div className="ra-ok" role="status">{children}</div> : null;
