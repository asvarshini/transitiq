import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { api, getToken, settingsToServerPrefs } from '../api';
import { LANGUAGES } from '../i18n';

const STORAGE_KEY = 'transitiq.settings';

export const DEFAULT_SETTINGS = {
  language: 'en',
  theme: 'light',
  seniorMode: false,
  highContrast: false,
  textScale: 1,
  reducedMotion: false,
  voiceOutput: false,
  modes: ['bus', 'city_bus', 'metro', 'train'],
  budget: '',
  maxWalkingM: 3000,
  maxTransfers: 3,
  wheelchair: false,
  stepFree: false,
  avoidStairs: false,
  requireVerified: false,
  notifyDeparture: true,
  notifyDisruption: true,
  notifyAccessibility: true,
};

function loadSettings() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { ...DEFAULT_SETTINGS };
    const parsed = JSON.parse(raw);
    const merged = { ...DEFAULT_SETTINGS, ...parsed };
    if (!LANGUAGES.some((l) => l.code === merged.language)) merged.language = 'en';
    if (!Array.isArray(merged.modes) || !merged.modes.length) merged.modes = [...DEFAULT_SETTINGS.modes];
    return merged;
  } catch {
    return { ...DEFAULT_SETTINGS };
  }
}

const SettingsContext = createContext(null);

export function SettingsProvider({ children }) {
  const [settings, setSettings] = useState(loadSettings);
  const { i18n } = useTranslation();
  const syncTimer = useRef(null);

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
    } catch {
      /* ignore */
    }
    document.documentElement.dataset.theme = settings.theme;
    document.documentElement.dataset.contrast = settings.highContrast ? 'high' : 'normal';
    document.documentElement.dataset.senior = settings.seniorMode ? 'true' : 'false';
    document.documentElement.dataset.motion = settings.reducedMotion ? 'reduce' : 'full';
    document.documentElement.style.fontSize = `${Math.round(16 * settings.textScale)}px`;
    const prefersReduced =
      typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    document.documentElement.dataset.motionPref = prefersReduced ? 'reduce' : 'full';
    if (i18n.language !== settings.language) i18n.changeLanguage(settings.language);
  }, [settings, i18n]);

  const pushToServer = useCallback((next) => {
    if (!getToken()) return;
    if (syncTimer.current) clearTimeout(syncTimer.current);
    syncTimer.current = setTimeout(() => {
      const payload = settingsToServerPrefs(next);
      delete payload.budget;
      api.prefs.update(payload).catch(() => {});
    }, 500);
  }, []);

  const updateSettings = useCallback((patch) => {
    setSettings((prev) => {
      const next = { ...prev, ...patch };
      pushToServer(next);
      return next;
    });
  }, [pushToServer]);

  const applyServerPrefs = useCallback((local) => {
    if (!local) return;
    setSettings((prev) => ({ ...prev, ...local }));
  }, []);

  const resetSettings = useCallback(() => setSettings({ ...DEFAULT_SETTINGS }), []);

  const value = useMemo(
    () => ({ settings, updateSettings, applyServerPrefs, resetSettings }),
    [settings, updateSettings, applyServerPrefs, resetSettings],
  );

  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings() {
  const ctx = useContext(SettingsContext);
  if (!ctx) throw new Error('useSettings must be used inside SettingsProvider');
  return ctx;
}
