import api from './api';

export const reportService = {
  listReports: async () => {
    return api.get('/reports');
  },

  getReport: async (reportId) => {
    return api.get(`/reports/${reportId}`);
  },

  compareSession: async (sessionId) => {
    return api.get('/reports/compare', { params: { session_id: sessionId } });
  },

  getExportCsvUrl: (reportId) => `/api/reports/${reportId}/export/csv`,
  getExportPdfUrl: (reportId) => `/api/reports/${reportId}/export/pdf`,

  listHistory: async () => {
    return api.get('/history');
  },

  getParticipantHistory: async (name) => {
    return api.get(`/history/participant/${encodeURIComponent(name)}`);
  },

  clearHistory: async () => {
    return api.delete('/history/clear');
  },

  getSettings: async () => {
    return api.get('/settings');
  },

  updateSettings: async (settings) => {
    return api.put('/settings', settings);
  },

  getDashboardOverview: async () => {
    return api.get('/dashboard/overview');
  },
};
