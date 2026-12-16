import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { api, getToken, serverPrefsToSettings, setToken } from '../api';
import { useSettings } from './SettingsContext';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(getToken()));
  const { applyServerPrefs } = useSettings();

  const applyUser = useCallback((u) => {
    setUser(u);
    if (u && u.preferences) applyServerPrefs(serverPrefsToSettings(u.preferences));
  }, [applyServerPrefs]);

  useEffect(() => {
    if (!getToken()) {
      setLoading(false);
      return;
    }
    let cancelled = false;
    api.auth
      .me()
      .then((res) => {
        if (!cancelled) applyUser(res.user);
      })
      .catch(() => {
        if (!cancelled) {
          setToken(null);
          setUser(null);
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [applyUser]);

  const login = useCallback(async (email, password) => {
    const res = await api.auth.login({ email, password });
    setToken(res.access_token);
    applyUser(res.user);
    return res.user;
  }, [applyUser]);

  const register = useCallback(async (name, email, password) => {
    const res = await api.auth.register({ name, email, password });
    setToken(res.access_token);
    applyUser(res.user);
    return res.user;
  }, [applyUser]);

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    if (!getToken()) return null;
    const res = await api.auth.me();
    applyUser(res.user);
    return res.user;
  }, [applyUser]);

  const value = useMemo(
    () => ({ user, loading, login, register, logout, refreshUser, isAdmin: user?.role === 'admin' }),
    [user, loading, login, register, logout, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
