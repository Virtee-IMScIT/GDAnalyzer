import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Bell, Menu, ChevronDown, LogOut, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { dashboardService } from '../services/api';
import { timeAgo } from '../utils/format';

export default function Header({ onToggle }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [q, setQ] = useState('');
  const [notes, setNotes] = useState([]);
  const [openBell, setOpenBell] = useState(false);
  const [openUser, setOpenUser] = useState(false);
  const wrap = useRef(null);

  // Notifications are derived from real, recently completed evaluations.
  useEffect(() => {
    let alive = true;
    dashboardService.getActivity()
      .then(d => {
        if (!alive) return;
        const seen = new Set();
        const items = [];
        for (const r of d.recent_evaluations || []) {
          if (seen.has(r.session_id)) continue;
          seen.add(r.session_id);
          items.push({ id: r.session_id, title: 'Evaluation completed', text: r.session_title || r.session_topic || 'GD session', time: timeAgo(r.created_at) });
          if (items.length === 5) break;
        }
        setNotes(items);
      })
      .catch(() => alive && setNotes([]));
    return () => { alive = false; };
  }, []);

  useEffect(() => {
    const close = (e) => { if (wrap.current && !wrap.current.contains(e.target)) { setOpenBell(false); setOpenUser(false); } };
    document.addEventListener('mousedown', close);
    return () => document.removeEventListener('mousedown', close);
  }, []);

  const submit = (e) => {
    e.preventDefault();
    if (q.trim()) navigate(`/sessions?q=${encodeURIComponent(q.trim())}`);
  };
  const initial = (user?.name || 'U').replace(/^(Dr|Prof|Mr|Ms|Mrs)\.?\s+/i, '').trim().charAt(0).toUpperCase();
  const role = (user?.role || 'evaluator').replace(/_/g, ' ');

  return (
    <header className="rs-header" ref={wrap}>
      <button className="rs-icon-btn" onClick={onToggle} aria-label="Toggle navigation"><Menu size={22} /></button>
      <form className="rs-search" onSubmit={submit} role="search">
        <Search size={17} />
        <input value={q} onChange={e => setQ(e.target.value)} placeholder="Search sessions, participants..." aria-label="Search sessions" />
      </form>
      <div className="rs-header-right">
        <div className="rs-pop-wrap">
          <button className="rs-icon-btn rs-bell" onClick={() => { setOpenBell(v => !v); setOpenUser(false); }} aria-label="Notifications">
            <Bell size={21} />{notes.length > 0 && <span className="rs-badge">{notes.length}</span>}
          </button>
          {openBell && (
            <div className="rs-pop" role="dialog" aria-label="Notifications">
              <div className="rs-pop-title">Notifications</div>
              {notes.length === 0 ? <div className="rs-pop-empty">No new notifications.</div> : notes.map(n => (
                <button key={n.id} className="rs-note" onClick={() => { setOpenBell(false); navigate(`/results/individual?session_id=${n.id}`); }}>
                  <strong>{n.title}</strong><span>{n.text}</span><em>{n.time}</em>
                </button>
              ))}
            </div>
          )}
        </div>
        <div className="rs-pop-wrap">
          <button className="rs-user" onClick={() => { setOpenUser(v => !v); setOpenBell(false); }} aria-haspopup="menu">
            <span className="rs-avatar">{initial}</span>
            <span className="rs-user-text"><strong>{user?.name || 'User'}</strong><small>{role}</small></span>
            <ChevronDown size={16} />
          </button>
          {openUser && (
            <div className="rs-pop rs-pop--menu" role="menu">
              <button role="menuitem" onClick={() => { setOpenUser(false); navigate('/management/profile'); }}><UserIcon size={15} /> Profile</button>
              <button role="menuitem" onClick={() => { logout(); navigate('/login'); }}><LogOut size={15} /> Log out</button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
