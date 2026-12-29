import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, PieChart, Pie, Cell
} from 'recharts';
import {
  Users, UserCheck, Trophy, BarChart3, Plus, ListChecks, FileText, Settings, ChevronRight, Eye,
  CalendarDays, Lightbulb, Sparkles
} from 'lucide-react';
import { dashboardService } from '../../services/api';
import { useAuth } from '../../context/AuthContext';
import { formatDateTime, greeting, timeAgo, trendLabel } from '../../utils/format';

const BAND_COLORS = ['#2F6BFF', '#8B5CF6', '#14B8A6', '#F59E0B'];

function Trend({ pct }) {
  const t = trendLabel(pct);
  if (!t) return <div className="rs-trend">No prior-week data yet</div>;
  return <div className={`rs-trend ${t.up ? '' : 'down'}`}><b>{t.up ? '↑' : '↓'} {t.text}</b> {t.suffix}</div>;
}

function Kpi({ icon: Icon, tone, label, value, unit, pct }) {
  return (
    <div className="rs-card rs-kpi">
      <div className={`rs-kpi-icon ${tone}`}><Icon size={26} /></div>
      <div>
        <div className="rs-kpi-label">{label}</div>
        <div className="rs-kpi-value">{value}{unit && <small> {unit}</small>}</div>
        <Trend pct={pct} />
      </div>
    </div>
  );
}

export default function DashboardOverview() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);

  const load = useCallback(() => {
    setError(null);
    dashboardService.getOverview().then(setData).catch(e => setError(e.message));
  }, []);
  useEffect(load, [load]);

  const firstName = (user?.name || 'there').replace(/^(Dr|Prof|Mr|Ms|Mrs)\.?\s+/i, '').split(' ')[0];
  const today = new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'short', day: 'numeric', year: 'numeric' });

  if (error) {
    return <div className="rs-alert" role="alert"><span>Could not load the dashboard: {error}</span><button className="rs-btn rs-btn--sm" onClick={load}>Retry</button></div>;
  }
  if (!data) {
    return <div className="rs-grid" aria-busy="true">
      <div className="rs-skeleton" style={{ height: 80 }} />
      <div className="rs-grid rs-kpis">{[0, 1, 2, 3].map(i => <div key={i} className="rs-skeleton" style={{ height: 120 }} />)}</div>
      <div className="rs-skeleton" style={{ height: 320 }} />
    </div>;
  }

  const { kpis, trends, activity_chart: chart, performance_distribution: dist, recent_sessions: recent, insights } = data;
  const avg10 = kpis.average_performance_score == null ? null : (kpis.average_performance_score / 10).toFixed(1);
  const chartData = chart.map(d => ({ ...d, avg10: d.average_score == null ? null : +(d.average_score / 10).toFixed(1) }));
  const hasChartData = chart.some(d => d.sessions || d.participants || d.average_score != null);
  const scoredTotal = dist.reduce((n, b) => n + b.count, 0);

  return (
    <div className="rs-dash">
      <div className="rs-dash-head">
        <div>
          <span className="rs-pill">Welcome Back</span>
          <h1 className="rs-h1">{greeting()}, {firstName}!</h1>
          <p className="rs-sub-h">Here&rsquo;s what&rsquo;s happening with your Group Discussion Evaluation System today.</p>
        </div>
        <div className="rs-card rs-date"><CalendarDays size={26} color="#2F6BFF" /><div><strong>{today}</strong></div></div>
      </div>

      <div className="rs-dash-grid">
        <div className="rs-dash-main">
          <div className="rs-grid rs-kpis">
            <Kpi icon={Users} tone="violet" label="Total Sessions" value={kpis.total_sessions} pct={trends.total_sessions} />
            <Kpi icon={UserCheck} tone="blue" label="Total Participants" value={kpis.total_participants} pct={trends.total_participants} />
            <Kpi icon={Trophy} tone="green" label="Average Score" value={avg10 ?? '—'} unit={avg10 ? '/ 10' : ''} pct={trends.average_score} />
            <Kpi icon={BarChart3} tone="pink" label="Completion Rate" value={kpis.completion_rate == null ? '—' : `${kpis.completion_rate}%`} pct={trends.completion_rate} />
          </div>

          <div className="rs-dash-charts">
            <section className="rs-card" aria-label="Session performance overview">
              <h2 className="rs-card-title">Session Performance Overview <span className="rs-pill">Last 7 Days</span></h2>
              {hasChartData ? (
                <div style={{ height: 270 }}>
                  <ResponsiveContainer>
                    <LineChart data={chartData} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
                      <CartesianGrid stroke="#EEF2FA" vertical={false} />
                      <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#6B7A99' }} axisLine={false} tickLine={false} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#6B7A99' }} axisLine={false} tickLine={false} />
                      <Tooltip />
                      <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
                      <Line name="Average Score (/10)" dataKey="avg10" stroke="#2F6BFF" strokeWidth={2.5} dot={{ r: 3 }} connectNulls={false} />
                      <Line name="Total Sessions" dataKey="sessions" stroke="#8B5CF6" strokeWidth={2.5} dot={{ r: 3 }} />
                      <Line name="Participants" dataKey="participants" stroke="#14B8A6" strokeWidth={2.5} dot={{ r: 3 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : <div className="rs-empty">No sessions in the last 7 days. Create a GD session to start tracking performance.</div>}
            </section>

            <section className="rs-card" aria-label="Score distribution">
              <h2 className="rs-card-title">Score Distribution</h2>
              {scoredTotal ? (
                <div className="rs-donut">
                  <div style={{ width: 170, height: 170, position: 'relative' }}>
                    <ResponsiveContainer>
                      <PieChart>
                        <Pie data={dist} dataKey="count" nameKey="range" innerRadius={55} outerRadius={80} paddingAngle={2} stroke="none">
                          {dist.map((_, i) => <Cell key={i} fill={BAND_COLORS[i]} />)}
                        </Pie>
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="rs-donut-center"><strong>{avg10}</strong><span>Average Score</span></div>
                  </div>
                  <ul className="rs-legend">
                    {dist.map((b, i) => <li key={b.range}><i style={{ background: BAND_COLORS[i] }} />{b.range}<b>{b.percent}%</b></li>)}
                  </ul>
                </div>
              ) : <div className="rs-empty">Scores appear here after your first completed evaluation.</div>}
            </section>
          </div>

          <section className="rs-card" aria-label="Recent GD sessions">
            <h2 className="rs-card-title">Recent GD Sessions <Link className="rs-btn rs-btn--sm" to="/sessions">View All →</Link></h2>
            {recent.length === 0 ? <div className="rs-empty">No sessions yet. <Link to="/sessions/create">Create your first session</Link>.</div> : (
              <div className="rs-table-wrap">
                <table className="rs-table">
                  <thead><tr><th>#</th><th>Topic</th><th>Date &amp; Time</th><th>Participants</th><th>Avg. Score</th><th>Status</th><th>Actions</th></tr></thead>
                  <tbody>
                    {recent.map((s, i) => (
                      <tr key={s.id}>
                        <td>{i + 1}</td>
                        <td><strong>{s.title || s.topic}</strong></td>
                        <td>{formatDateTime(s.scheduled_time || s.created_at)}</td>
                        <td>{s.participant_count || '—'}</td>
                        <td>{s.overall_group_score == null ? '—' : `${s.overall_group_score} / 100`}</td>
                        <td><span className={`rs-status ${s.status}`}>{s.status}</span></td>
                        <td><button className="rs-icon-btn" aria-label={`View ${s.title}`} onClick={() => navigate(`/results/individual?session_id=${s.id}`)}><Eye size={17} color="#2F6BFF" /></button></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>

        <aside className="rs-dash-side">
          <div className="rs-card rs-hero-card">
            <h3><Sparkles size={16} style={{ verticalAlign: -2 }} /> Create New GD Session</h3>
            <p>Start a new group discussion and let AI evaluate the participants.</p>
            <Link className="rs-btn" to="/sessions/create"><Plus size={16} /> Create Session</Link>
          </div>

          <section className="rs-card">
            <h2 className="rs-card-title">Quick Actions</h2>
            {[
              { to: '/sessions', icon: ListChecks, t: 'View All Sessions', s: 'Check past and ongoing sessions' },
              { to: '/management/participants', icon: Users, t: 'Manage Participants', s: 'Add or manage participants' },
              { to: '/results/individual', icon: FileText, t: 'Generate Reports', s: 'View detailed evaluation reports' },
              { to: '/management/settings', icon: Settings, t: 'Settings', s: 'Configure system settings' },
            ].map(({ to, icon: I, t, s }) => (
              <Link key={to} to={to} className="rs-list-link"><span className="rs-tile"><I size={18} /></span><span style={{ flex: 1 }}><strong>{t}</strong><small>{s}</small></span><ChevronRight size={16} color="#6B7A99" /></Link>
            ))}
          </section>

          <section className="rs-card">
            <h2 className="rs-card-title"><span><Lightbulb size={17} color="#8B5CF6" style={{ verticalAlign: -3 }} /> AI Insights</span></h2>
            {insights.length === 0 ? <div className="rs-empty">Insights are generated from completed evaluations.</div> : insights.map(n => (
              <div key={n.title} className="rs-insight"><strong>{n.title}</strong><p>{n.text}</p></div>
            ))}
          </section>
        </aside>
      </div>
    </div>
  );
}
