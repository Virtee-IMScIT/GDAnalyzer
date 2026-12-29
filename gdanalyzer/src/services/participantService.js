import api from './api';

export const participantService = {
  listParticipants: async () => {
    return api.get('/participants');
  },

  getParticipant: async (id) => {
    return api.get(`/participants/${id}`);
  },

  createParticipant: async (data) => {
    return api.post('/participants', data);
  },

  updateParticipant: async (id, data) => {
    return api.put(`/participants/${id}`, data);
  },

  deleteParticipant: async (id) => {
    return api.delete(`/participants/${id}`);
  },
};
