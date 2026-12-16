const TOKEN_KEY = 'transitiq.token';
const BASE = '/api';

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage may be unavailable */
  }
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

export async function apiRequest(path, options = {}) {
  const { method = 'GET', body, formData = false } = options;
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const opts = { method, headers };
  if (body !== undefined) {
    if (formData) {
      opts.body = body;
    } else {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
  }
  let res;
  try {
    res = await fetch(BASE + path, opts);
  } catch {
    throw new ApiError('network', 0);
  }
  let data = null;
  try {
    data = await res.json();
  } catch {
    data = null;
  }
  if (!res.ok) {
    let detail = data && (data.detail || data.message);
    if (Array.isArray(detail)) {
      detail = detail.map((d) => d.msg || JSON.stringify(d)).join('; ');
    }
    throw new ApiError(detail || `Request failed (${res.status})`, res.status);
  }
  return data;
}

const qs = (params) => {
  const s = new URLSearchParams();
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') s.set(k, v);
  });
  const str = s.toString();
  return str ? `?${str}` : '';
};

export const api = {
  auth: {
    register: (payload) => apiRequest('/auth/register', { method: 'POST', body: payload }),
    login: (payload) => apiRequest('/auth/login', { method: 'POST', body: payload }),
    me: () => apiRequest('/auth/me'),
    updateName: (name) => apiRequest('/auth/me', { method: 'PUT', body: { name } }),
  },
  locations: {
    search: (q, limit = 8) => apiRequest(`/locations/search${qs({ q, limit })}`),
    reverse: (lat, lon) => apiRequest(`/locations/reverse${qs({ lat, lon })}`),
    popular: () => apiRequest('/locations/popular'),
  },
  journeys: {
    plan: (payload) => apiRequest('/journeys/plan', { method: 'POST', body: payload }),
    recover: (payload) => apiRequest('/journeys/recover', { method: 'POST', body: payload }),
  },
  saved: {
    list: () => apiRequest('/saved-journeys'),
    create: (payload) => apiRequest('/saved-journeys', { method: 'POST', body: payload }),
    remove: (id) => apiRequest(`/saved-journeys/${id}`, { method: 'DELETE' }),
  },
  history: {
    list: () => apiRequest('/history'),
    clear: () => apiRequest('/history', { method: 'DELETE' }),
  },
  prefs: {
    get: () => apiRequest('/preferences'),
    update: (payload) => apiRequest('/preferences', { method: 'PUT', body: payload }),
  },
  favourites: {
    list: () => apiRequest('/favourites'),
    add: (payload) => apiRequest('/favourites', { method: 'POST', body: payload }),
    remove: (id) => apiRequest(`/favourites/${id}`, { method: 'DELETE' }),
  },
  notifications: {
    list: () => apiRequest('/notifications'),
    read: (id) => apiRequest(`/notifications/${id}/read`, { method: 'POST' }),
    readAll: () => apiRequest('/notifications/read-all', { method: 'POST' }),
    clear: () => apiRequest('/notifications', { method: 'DELETE' }),
  },
  reports: {
    list: (params) => apiRequest(`/reports${qs(params)}`),
    create: (formData) => apiRequest('/reports', { method: 'POST', body: formData, formData: true }),
    vote: (id, vote) => apiRequest(`/reports/${id}/vote`, { method: 'POST', body: { vote } }),
    flag: (id) => apiRequest(`/reports/${id}/flag`, { method: 'POST' }),
  },
  assistant: {
    chat: (payload) => apiRequest('/assistant/chat', { method: 'POST', body: payload }),
  },
  alerts: {
    list: () => apiRequest('/alerts'),
  },
  admin: {
    stats: () => apiRequest('/admin/stats'),
    reports: (params) => apiRequest(`/admin/reports${qs(params)}`),
    updateReport: (id, status) => apiRequest(`/admin/reports/${id}/status`, { method: 'PATCH', body: { status } }),
    users: (params) => apiRequest(`/admin/users${qs(params)}`),
    errors: () => apiRequest('/admin/errors'),
    gtfsImport: (formData) => apiRequest('/admin/gtfs/import', { method: 'POST', body: formData, formData: true }),
    gtfsImports: () => apiRequest('/admin/gtfs/imports'),
  },
};

export const SERVER_PREF_MAP = {
  language: 'language',
  theme: 'theme',
  seniorMode: 'senior_mode',
  highContrast: 'high_contrast',
  textScale: 'text_scale',
  reducedMotion: 'reduced_motion',
  wheelchair: 'wheelchair',
  stepFree: 'step_free',
  avoidStairs: 'avoid_stairs',
  requireVerified: 'require_verified_accessible',
  maxWalkingM: 'max_walking_m',
  maxTransfers: 'max_transfers',
  modes: 'preferred_modes',
  voiceOutput: 'voice_output',
  notifyDeparture: 'notify_departure',
  notifyDisruption: 'notify_disruption',
  notifyAccessibility: 'notify_accessibility',
};

export function settingsToServerPrefs(settings) {
  const out = {};
  Object.entries(SERVER_PREF_MAP).forEach(([local, server]) => {
    if (settings[local] !== undefined) out[server] = settings[local];
  });
  return out;
}

export function serverPrefsToSettings(prefs) {
  const out = {};
  Object.entries(SERVER_PREF_MAP).forEach(([local, server]) => {
    if (prefs[server] !== undefined) out[local] = prefs[server];
  });
  return out;
}
