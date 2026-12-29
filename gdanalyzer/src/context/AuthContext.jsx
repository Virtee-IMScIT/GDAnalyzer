import React, { createContext, useContext, useState, useEffect } from 'react';
import { authService, tokenStore } from '../services/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    return tokenStore.getUser();
  });
  const [token, setToken] = useState(() => tokenStore.get());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function loadUser() {
      // No token => genuinely logged out. No placeholder identity is invented.
      if (!token) {
        setUser(null);
        setLoading(false);
        return;
      }
      try {
        const profile = await authService.getCurrentUser();
        if (!cancelled) {
          setUser(profile);
          tokenStore.setUser(profile);
        }
      } catch (err) {
        // Token rejected or backend unreachable: drop the session safely.
        if (!cancelled) {
          authService.logout();
          setUser(null);
          setToken(null);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadUser();
    return () => { cancelled = true; };
  }, [token]);

  const login = async (email, password, remember = true) => {
    const res = await authService.login(email, password, remember);
    setUser(res.user);
    setToken(res.access_token);
    return res;
  };

  const register = async (name, email, password, organization) => {
    const res = await authService.register(name, email, password, organization);
    setUser(res.user);
    setToken(res.access_token);
    return res;
  };

  const logout = () => {
    authService.logout();
    setUser(null);
    setToken(null);
  };

  const updateProfile = async (data) => {
    const updated = await authService.updateProfile(data);
    setUser(updated);
    return updated;
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, updateProfile, isAuthenticated: !!user && !!token }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
