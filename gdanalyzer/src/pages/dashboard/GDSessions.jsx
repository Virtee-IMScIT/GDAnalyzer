import React, { useState, useEffect } from 'react';
import { NavLink, useSearchParams } from 'react-router-dom';
import {
  Calendar,
  Search,
  Filter,
  Plus,
  Play,
  FileText,
  Clock,
  Trash2,
  Users,
  Award,
  ExternalLink
} from 'lucide-react';
import StatusBadge from '../../components/StatusBadge';
import { sessionService } from '../../services/api';

export default function GDSessions() {
  const [sessions, setSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchParams] = useSearchParams();
  const [searchTerm, setSearchTerm] = useState(searchParams.get('q') || '');

  const loadSessions = async () => {
    setLoading(true);
    try {
      const data = await sessionService.listSessions(statusFilter === 'all' ? null : statusFilter);
      setSessions(data);
    } catch (err) {
      console.warn('Error loading sessions:', err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSessions();
  }, [statusFilter]);

  const handleDelete = async (id) => {
    if (window.confirm('Are you sure you want to delete this GD Session?')) {
      try {
        await sessionService.deleteSession(id);
        loadSessions();
      } catch (err) {
        alert(err.message);
      }
    }
  };

  const filteredSessions = sessions.filter((s) => {
    if (!searchTerm) return true;
    const term = searchTerm.toLowerCase();
    return (
      s.title?.toLowerCase().includes(term) ||
      s.topic?.toLowerCase().includes(term) ||
      s.description?.toLowerCase().includes(term)
    );
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      {/* Top Filter and Actions Toolbar */}
      <div className="card" style={{ padding: '16px 24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flex: 1, minWidth: '280px' }}>
            <div style={{ position: 'relative', width: '100%', maxWidth: '360px' }}>
              <input
                type="text"
                className="form-control"
                placeholder="Search topic or session title..."
                style={{ paddingLeft: '38px' }}
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
              <Search size={16} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            </div>

            {/* Status Tabs */}
            <div style={{ display: 'flex', gap: '6px' }}>
              {['all', 'completed', 'active', 'scheduled'].map((st) => (
                <button
                  key={st}
                  className={`btn btn-sm ${statusFilter === st ? 'btn-primary' : 'btn-secondary'}`}
                  style={{ textTransform: 'capitalize' }}
                  onClick={() => setStatusFilter(st)}
                >
                  {st}
                </button>
              ))}
            </div>
          </div>

          <NavLink to="/sessions/create" className="btn btn-primary">
            <Plus size={16} />
            <span>Create GD Session</span>
          </NavLink>
        </div>
      </div>

      {/* Sessions Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(360px, 1fr))', gap: '20px' }}>
        {filteredSessions.map((s) => (
          <div key={s.id} className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px' }}>
                <StatusBadge status={s.status} />
                <span style={{ fontSize: '12px', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                  <Clock size={13} />
                  <span>{s.duration_seconds ? `${Math.round(s.duration_seconds / 60)} mins` : '10 mins'}</span>
                </span>
              </div>

              <h3 style={{ fontSize: '17px', fontWeight: 700, marginBottom: '6px', color: 'var(--text-primary)' }}>
                {s.title}
              </h3>

              <div style={{ fontSize: '13px', color: 'var(--primary)', fontWeight: 600, marginBottom: '10px' }}>
                Topic: {s.topic}
              </div>

              <p style={{ fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5, marginBottom: '18px' }}>
                {s.description || 'Structured group assessment examining communication clarity, peer balance, and semantic relevance.'}
              </p>
            </div>

            <div style={{ borderTop: '1px solid var(--border-light)', paddingTop: '14px', marginTop: '10px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '14px', fontSize: '12.5px' }}>
                <span style={{ display: 'flex', alignItems: 'center', gap: '6px', color: 'var(--text-secondary)' }}>
                  <Users size={14} />
                  <span>{s.participant_count || s.expected_participants || 0} Speakers (Slot: {s.slot_seconds ? `${s.slot_seconds}s` : '—'})</span>
                </span>
                {s.overall_group_score ? (
                  <span style={{ fontWeight: 700, color: 'var(--primary)', display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <Award size={14} />
                    <span>{s.overall_group_score} / 100</span>
                  </span>
                ) : (
                  <span style={{ color: 'var(--text-muted)' }}>Not Evaluated</span>
                )}
              </div>

              <div style={{ display: 'flex', gap: '8px' }}>
                <NavLink to="/evaluation/live" className="btn btn-primary btn-sm" style={{ flex: 1 }}>
                  <Play size={14} />
                  <span>Launch Live</span>
                </NavLink>
                <NavLink to="/results/comparison" className="btn btn-secondary btn-sm" style={{ flex: 1 }}>
                  <FileText size={14} />
                  <span>Audit</span>
                </NavLink>
                <button
                  className="btn btn-secondary btn-sm btn-icon"
                  onClick={() => handleDelete(s.id)}
                  title="Delete Session"
                >
                  <Trash2 size={14} color="var(--danger)" />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>

      {filteredSessions.length === 0 && !loading && (
        <div className="card" style={{ textAlign: 'center', padding: '60px 20px', color: 'var(--text-secondary)' }}>
          <Calendar size={48} color="#CBD5E1" style={{ marginBottom: '16px' }} />
          <h3>No Group Discussion Sessions Found</h3>
          <p style={{ marginTop: '4px', marginBottom: '20px' }}>Create a new discussion session or modify your search filters.</p>
          <NavLink to="/sessions/create" className="btn btn-primary">
            <Plus size={16} />
            <span>Create First Session</span>
          </NavLink>
        </div>
      )}
    </div>
  );
}
