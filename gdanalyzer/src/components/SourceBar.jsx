import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { listSources } from '../services/transcriptSource';

/** Shows what data the page is analysing and lets the user switch (full reload keeps pages simple). */
export default function SourceBar() {
  const [sources, setSources] = useState(null);
  const q = new URLSearchParams(window.location.search);
  const current = q.get('session_id') || (q.get('source') === 'sample' ? 'sample' : '');

  useEffect(() => { listSources().then(setSources).catch(() => setSources([])); }, []);
  if (!sources) return null;

  const value = current || (sources[0] ? String(sources[0].id) : 'sample');
  const isSample = value === 'sample';
  const change = (v) => {
    const next = new URLSearchParams(window.location.search);
    next.delete('session_id'); next.delete('source');
    if (v === 'sample') next.set('source', 'sample'); else next.set('session_id', v);
    window.location.search = next.toString();
  };

  return (
    <div className={`rs-card rs-source ${isSample ? 'is-demo' : ''}`} role="region" aria-label="Analysis data source">
      <strong>Analysing:</strong>
      <select className="rs-select" style={{ maxWidth: 380, height: 38 }} value={value} onChange={e => change(e.target.value)} aria-label="Data source">
        {sources.map(s => <option key={s.id} value={s.id}>{s.title || s.topic}</option>)}
        <option value="sample">Built-in sample transcript (demo data)</option>
      </select>
      {isSample
        ? <span className="rs-demo-badge">DEMO DATA · not one of your sessions</span>
        : <span className="rs-real-badge">Your session</span>}
      {sources.length === 0 && <span className="rs-sub-h" style={{ fontSize: 13 }}>No evaluated sessions yet — <Link to="/sessions/create">create one</Link> to analyse real discussions.</span>}
    </div>
  );
}
