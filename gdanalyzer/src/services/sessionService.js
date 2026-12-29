import api from './api';

export const sessionService = {
  listSessions: async (status = null) => {
    return api.get('/sessions', { params: status ? { status } : {} });
  },

  getSession: async (sessionId) => {
    return api.get(`/sessions/${sessionId}`);
  },

  createSession: async (sessionData) => {
    return api.post('/sessions', sessionData);
  },

  updateSession: async (sessionId, updateData) => {
    return api.put(`/sessions/${sessionId}`, updateData);
  },

  deleteSession: async (sessionId) => {
    return api.delete(`/sessions/${sessionId}`);
  },
};
