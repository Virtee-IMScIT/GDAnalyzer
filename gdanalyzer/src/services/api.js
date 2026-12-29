import axios from 'axios';

/** Session storage: "Remember me" => localStorage, otherwise sessionStorage (cleared on browser close). */
export const tokenStore = {
  get: () => localStorage.getItem('gda_token') || sessionStorage.getItem('gda_token'),
  getUser: () => {
    try { return JSON.parse(localStorage.getItem('gda_user') || sessionStorage.getItem('gda_user') || 'null'); } catch { return null; }
  },
  set: (token, user, remember = true) => {
    tokenStore.clear();
    const store = remember ? localStorage : sessionStorage;
    store.setItem('gda_token', token);
    if (user) store.setItem('gda_user', JSON.stringify(user));
  },
  setUser: (user) => {
    const store = localStorage.getItem('gda_token') ? localStorage : sessionStorage;
    store.setItem('gda_user', JSON.stringify(user));
  },
  clear: () => ['gda_token', 'gda_user'].forEach(k => { localStorage.removeItem(k); sessionStorage.removeItem(k); }),
};

// Base Axios instance pointing to /api
const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 45000,
});

// Inject Authorization token from localStorage if present
api.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Intercept errors and provide readable messages
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const url = error.config?.url || '';
    const isCredentialCall = /\/auth\/(login|register|forgot-password|reset-password)/.test(url);
    if (error.response?.status === 401 && !isCredentialCall && tokenStore.get()) {
      tokenStore.clear();
      if (!location.pathname.startsWith('/login')) location.assign('/login?expired=1');
    }
    const status = error.response?.status;
    const detail = error.response?.data?.detail;
    let message;
    if (!error.response) {
      message = 'Cannot reach the GDAnalyzer server. Start it with “npm run dev:all” (or “npm run start:backend” in a second terminal) and try again.';
    } else if (!detail && [500, 502, 503, 504].includes(status)) {
      message = 'The GDAnalyzer server is not responding correctly. Make sure the backend is running (npm run start:backend, port 8000) and check its terminal for errors.';
    } else {
      message = (typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(d => d.msg).join('; ') : null) || error.message || 'API request failed';
    }
    return Promise.reject(new Error(message));
  }
);

// ==================== AUTH API ====================
export const authService = {
  login: async (email, password, remember = true) => {
    const res = await api.post('/auth/login', { email, password });
    if (res.data.access_token) tokenStore.set(res.data.access_token, res.data.user, remember);
    return res.data;
  },

  register: async (name, email, password, organization) => {
    const res = await api.post('/auth/register', { name, email, password, organization, consent_accepted: true });
    if (res.data.access_token) tokenStore.set(res.data.access_token, res.data.user, true);
    return res.data;
  },

  forgotPassword: async (email) => {
    const res = await api.post('/auth/forgot-password', { email });
    return res.data;
  },

  resetPassword: async (email, recovery_code, new_password) => {
    const res = await api.post('/auth/reset-password', { email, recovery_code, new_password });
    return res.data;
  },

  getCurrentUser: async () => {
    const res = await api.get('/auth/me');
    return res.data.user;
  },

  updateProfile: async (data) => {
    const res = await api.put('/auth/profile', data);
    if (res.data.user) tokenStore.setUser(res.data.user);
    return res.data.user;
  },

  changePassword: async (current_password, new_password) => {
    const res = await api.post('/auth/change-password', { current_password, new_password });
    return res.data;
  },

  logout: () => tokenStore.clear()
};

// ==================== DASHBOARD API ====================
export const dashboardService = {
  getOverview: async () => {
    const res = await api.get('/dashboard/overview');
    return res.data;
  },

  getActivity: async () => {
    const res = await api.get('/dashboard/activity');
    return res.data;
  }
};

// ==================== SESSIONS API ====================
export const sessionService = {
  listSessions: async (status) => {
    const params = status ? { status } : {};
    const res = await api.get('/sessions', { params });
    return res.data.sessions || [];
  },

  getSession: async (id) => {
    const res = await api.get(`/sessions/${id}`);
    return res.data.session;
  },

  createSession: async (data) => {
    const res = await api.post('/sessions', data);
    return res.data.session;
  },

  updateSession: async (id, data) => {
    const res = await api.put(`/sessions/${id}`, data);
    return res.data.session;
  },

  deleteSession: async (id) => {
    const res = await api.delete(`/sessions/${id}`);
    return res.data;
  }
};

// ==================== PARTICIPANTS API ====================
export const participantService = {
  listParticipants: async () => {
    const res = await api.get('/participants');
    return res.data.participants || [];
  },

  getParticipant: async (id) => {
    const res = await api.get(`/participants/${id}`);
    return res.data.participant;
  },

  createParticipant: async (data) => {
    const res = await api.post('/participants', data);
    return res.data.participant;
  },

  updateParticipant: async (id, data) => {
    const res = await api.put(`/participants/${id}`, data);
    return res.data.participant;
  },

  deleteParticipant: async (id) => {
    const res = await api.delete(`/participants/${id}`);
    return res.data;
  }
};

// ==================== EVALUATION AI MODULES API ====================
export const evaluationService = {
  getSampleTranscript: async () => {
    const res = await api.get('/evaluation/sample-transcript');
    return res.data;
  },

  // Module 1
  evaluateSpeakers: async (segments, slot_seconds = 120, fixed_slots = false) => {
    const res = await api.post('/evaluation/speakers', { segments, slot_seconds, fixed_slots });
    return res.data.data;
  },

  // Module 2
  transcribeMedia: async (fileOrText, isPastedText = false, modelSize = 'base') => {
    if (isPastedText) {
      const formData = new FormData();
      formData.append('transcript_text', fileOrText);
      const res = await api.post('/evaluation/transcribe', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      return res.data;
    } else {
      const formData = new FormData();
      formData.append('file', fileOrText);
      formData.append('model_size', modelSize);
      const res = await api.post('/evaluation/transcribe', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      return res.data;
    }
  },

  // Module 3
  evaluateSpeechQuality: async (segments, speaker = null, slot_seconds = 120) => {
    const payload = { segments, slot_seconds };
    if (speaker) payload.speaker = speaker;
    const res = await api.post('/evaluation/speech-quality', payload);
    return res.data.data;
  },

  // Module 4
  evaluateContent: async (topic, segments, relThresh = 0.45, bordThresh = 0.30) => {
    const res = await api.post('/evaluation/content', {
      topic,
      segments,
      relevant_threshold: relThresh,
      borderline_threshold: bordThresh
    });
    return res.data.data;
  },

  // Module 5
  evaluateSentiment: async (segments) => {
    const res = await api.post('/evaluation/sentiment', { segments });
    return res.data.data;
  },

  // Modules 6 & 7
  getVisualStatus: async () => {
    const res = await api.get('/evaluation/visual/status');
    return res.data;
  },

  evaluateVisual: async (payload = {}) => {
    const res = await api.post('/evaluation/visual', payload);
    return res.data;
  },

  // Module 8
  evaluateScoring: async (payload) => {
    const res = await api.post('/evaluation/score', payload);
    return res.data;
  },

  // Complete Pipeline Runner
  runCompleteEvaluation: async (payload) => {
    const res = await api.post('/evaluation/run', payload);
    return res.data;
  }
};

// ==================== REPORTS API ====================
export const reportService = {
  listReports: async () => {
    const res = await api.get('/reports');
    return res.data.reports || [];
  },

  getReport: async (id) => {
    const res = await api.get(`/reports/${id}`);
    return res.data.report;
  },

  compareSession: async (sessionId) => {
    const res = await api.get(`/reports/compare?session_id=${sessionId}`);
    return res.data;
  },

  getCsvExportUrl: (reportId) => `/api/reports/${reportId}/export/csv`,
  getPdfExportUrl: (reportId) => `/api/reports/${reportId}/export/pdf`
};

// ==================== HISTORY API ====================
export const historyService = {
  listHistory: async () => {
    const res = await api.get('/history');
    return res.data;
  },

  getParticipantHistory: async (name) => {
    const res = await api.get(`/history/participant/${encodeURIComponent(name)}`);
    return res.data.history || [];
  },

  getSessionRecords: async (sessionId) => {
    const res = await api.get(`/history/${sessionId}`);
    return res.data.records || [];
  },

  clearHistory: async () => {
    const res = await api.delete('/history/clear');
    return res.data;
  }
};

// ==================== SETTINGS API ====================
export const settingsService = {
  getSettings: async () => {
    const res = await api.get('/settings');
    return res.data.settings;
  },

  updateSettings: async (settings) => {
    const res = await api.put('/settings', settings);
    return res.data.settings;
  }
};

// Aliases and convenience wrappers
export const sessionAPI = {
  getAll: async () => ({ data: await sessionService.listSessions() }),
  getById: async (id) => ({ data: await sessionService.getSession(id) }),
  create: async (data) => ({ data: await sessionService.createSession(data) }),
  update: async (id, data) => ({ data: await sessionService.updateSession(id, data) }),
  delete: async (id) => ({ data: await sessionService.deleteSession(id) })
};

export const participantAPI = {
  getAll: async () => ({ data: await participantService.listParticipants() }),
  getById: async (id) => ({ data: await participantService.getParticipant(id) }),
  create: async (data) => ({ data: await participantService.createParticipant(data) }),
  update: async (id, data) => ({ data: await participantService.updateParticipant(id, data) }),
  delete: async (id) => ({ data: await participantService.deleteParticipant(id) })
};

export const evaluationAPI = {
  ...evaluationService,
  getReports: async (sessionId) => {
    try {
      return await api.get(`/reports/session/${sessionId}`);
    } catch {
      return { data: null };
    }
  },
  downloadPdf: async (sessionId) => api.get(`/reports/session/${sessionId}/pdf`, { responseType: 'blob' }),
  downloadCsv: async (sessionId) => api.get(`/reports/session/${sessionId}/csv`, { responseType: 'blob' })
};

export const settingsAPI = {
  get: async () => ({ data: await settingsService.getSettings() }),
  update: async (data) => ({ data: await settingsService.updateSettings(data) })
};

/** Download a stored-evaluation export (pdf | csv | xlsx) with the auth header; throws a readable Error. */
export async function downloadSessionReport(sessionId, kind) {
  try {
    const res = await api.get(`/reports/session/${sessionId}/${kind}`, { responseType: 'blob' });
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url; a.download = `GDAnalyzer_Report_Session_${sessionId}.${kind}`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  } catch (err) {
    throw new Error(err.message === 'Request failed with status code 404'
      ? 'This session has no evaluation results yet. Run an evaluation first.' : err.message);
  }
}

export default api;

