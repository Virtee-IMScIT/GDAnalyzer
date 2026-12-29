import api from './api';

export const authService = {
  login: async (email, password, rememberMe = false) => {
    const res = await api.post('/auth/login', { email, password, remember_me: rememberMe });
    if (res.access_token) {
      localStorage.setItem('gda_token', res.access_token);
      localStorage.setItem('gda_user', JSON.stringify(res.user));
    }
    return res;
  },

  register: async (name, email, password, organization, consentAccepted = true) => {
    const res = await api.post('/auth/register', {
      name,
      email,
      password,
      organization,
      consent_accepted: consentAccepted,
    });
    if (res.access_token) {
      localStorage.setItem('gda_token', res.access_token);
      localStorage.setItem('gda_user', JSON.stringify(res.user));
    }
    return res;
  },

  forgotPassword: async (email) => {
    return api.post('/auth/forgot-password', { email });
  },

  resetPassword: async (email, recoveryCode, newPassword) => {
    return api.post('/auth/reset-password', {
      email,
      recovery_code: recoveryCode,
      new_password: newPassword,
    });
  },

  getProfile: async () => {
    return api.get('/auth/me');
  },

  updateProfile: async (data) => {
    return api.put('/auth/profile', data);
  },

  logout: () => {
    localStorage.removeItem('gda_token');
    localStorage.removeItem('gda_user');
  },

  getCurrentUser: () => {
    const stored = localStorage.getItem('gda_user');
    return stored ? JSON.parse(stored) : null;
  },

  isAuthenticated: () => {
    return !!localStorage.getItem('gda_token');
  },
};
