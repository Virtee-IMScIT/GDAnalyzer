import api, { evaluationService, sessionService, reportService } from './api';

const mmss = (t) => `${String(Math.floor((t || 0) / 60)).padStart(2, '0')}:${String(Math.floor((t || 0) % 60)).padStart(2, '0')}`;

/** Which sessions can feed the analysis modules: the user's own sessions that have a stored evaluation. */
export async function listSources() {
  const [sessions, reports] = await Promise.all([sessionService.listSessions(), reportService.listReports()]);
  const done = new Set(reports.map(r => r.session_id));
  return sessions.filter(s => done.has(s.id));
}

/**
 * Resolve the active transcript. Priority: ?session_id=N, then ?source=sample, then the user's latest
 * evaluated session, then (only if they have none) the built-in sample — always flagged isSample.
 */
export async function getActiveTranscript() {
  const q = new URLSearchParams(window.location.search);
  let id = q.get('session_id');
  if (!id && q.get('source') !== 'sample') {
    const list = await listSources();
    if (list[0]) id = String(list[0].id);
  }
  if (id) {
    const res = await api.get(`/evaluation/session/${id}/transcript`);
    const d = res.data;
    return {
      isSample: false, sessionId: d.session_id, title: d.title, topic: d.topic, segments: d.segments,
      raw_text: d.segments.map(s => `[${mmss(s.start)}] ${s.speaker}: ${s.text}`).join('\n'),
    };
  }
  const s = await evaluationService.getSampleTranscript();
  return { ...s, isSample: true, title: 'Built-in sample transcript' };
}
