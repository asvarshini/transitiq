import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Bell, BellRing, Check, Clock, MapPin, Route as RouteIcon, Save, Settings2, Trash2, User as UserIcon,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useSettings } from '../context/SettingsContext';
import { useToast } from '../context/ToastContext';
import LanguageSelector from '../components/LanguageSelector';
import { ACCESS_STATUS_KEY, formatDateTime, formatDuration, MODE_KEYS } from '../utils';

const TABS = ['account', 'prefs', 'saved', 'recent', 'notifications'];
const MODE_OPTIONS = ['bus', 'city_bus', 'metro', 'train'];

function plannerLink(source, destination) {
  const s = encodeURIComponent(`${source.name}|${source.lat}|${source.lon}`);
  const d = encodeURIComponent(`${destination.name}|${destination.lat}|${destination.lon}`);
  return `/?s=${s}&d=${d}&go=1`;
}

export default function ProfilePage({ onOpenA11y }) {
  const { t, i18n } = useTranslation();
  const { user, loading: authLoading, refreshUser } = useAuth();
  const { settings, updateSettings } = useSettings();
  const { toast } = useToast();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const tab = TABS.includes(searchParams.get('tab')) ? searchParams.get('tab') : 'account';
  const setTab = (tb) => setSearchParams({ tab: tb });

  const [name, setName] = useState(user?.name || '');
  const [saved, setSaved] = useState([]);
  const [savedLoading, setSavedLoading] = useState(false);
  const [savedOffline, setSavedOffline] = useState(false);
  const [history, setHistory] = useState([]);
  const [notes, setNotes] = useState([]);
  const [browserPerm, setBrowserPerm] = useState(typeof Notification !== 'undefined' ? Notification.permission : 'unsupported');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user) setName(user.name);
  }, [user]);

  const loadSaved = useCallback(async () => {
    if (!user) return;
    setSavedLoading(true);
    setSavedOffline(false);
    try {
      const res = await api.saved.list();
      setSaved(res.items || []);
      try {
        localStorage.setItem('transitiq.savedCache', JSON.stringify(res.items || []));
      } catch {
        /* ignore */
      }
    } catch {
      setSavedOffline(true);
      try {
        setSaved(JSON.parse(localStorage.getItem('transitiq.savedCache') || '[]'));
      } catch {
        setSaved([]);
      }
    } finally {
      setSavedLoading(false);
    }
  }, [user]);

  const loadHistory = useCallback(async () => {
    if (user) {
      try {
        const res = await api.history.list();
        setHistory(res.items || []);
      } catch {
        setHistory([]);
      }
    } else {
      try {
        const local = JSON.parse(localStorage.getItem('transitiq.recentSearches') || '[]');
        setHistory(local.map((r, i) => ({ id: `local-${i}`, source: r.source, destination: r.destination, created_at: r.at, result_count: r.count })));
      } catch {
        setHistory([]);
      }
    }
  }, [user]);

  const loadNotes = useCallback(async () => {
    if (!user) return;
    try {
      const res = await api.notifications.list();
      setNotes(res.items || []);
    } catch {
      setNotes([]);
    }
  }, [user]);

  useEffect(() => {
    if (tab === 'saved') loadSaved();
    if (tab === 'recent') loadHistory();
    if (tab === 'notifications') loadNotes();
  }, [tab, loadSaved, loadHistory, loadNotes]);

  const saveName = async (e) => {
    e.preventDefault();
    if (name.trim().length < 2) {
      toast(t('auth.errorName'), 'error');
      return;
    }
    setBusy(true);
    try {
      await api.auth.updateName(name.trim());
      await refreshUser();
      toast(t('profile.nameSaved'), 'success');
    } catch (err) {
      toast(err.message || t('general.error'), 'error');
    } finally {
      setBusy(false);
    }
  };

  const deleteSaved = async (id) => {
    try {
      await api.saved.remove(id);
      setSaved((prev) => prev.filter((s) => s.id !== id));
      try {
        const next = saved.filter((s) => s.id !== id);
        localStorage.setItem('transitiq.savedCache', JSON.stringify(next));
      } catch {
        /* ignore */
      }
    } catch (err) {
      toast(err.message || t('general.error'), 'error');
    }
  };

  const clearHistory = async () => {
    try {
      if (user) await api.history.clear();
      localStorage.removeItem('transitiq.recentSearches');
      setHistory([]);
      toast(t('profile.historyCleared'), 'success');
    } catch (err) {
      toast(err.message || t('general.error'), 'error');
    }
  };

  const readNote = async (id) => {
    try {
      await api.notifications.read(id);
      setNotes((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
    } catch {
      /* ignore */
    }
  };

  const readAll = async () => {
    try {
      await api.notifications.readAll();
      setNotes((prev) => prev.map((n) => ({ ...n, read: true })));
    } catch {
      /* ignore */
    }
  };

  const clearNotes = async () => {
    try {
      await api.notifications.clear();
      setNotes([]);
    } catch {
      /* ignore */
    }
  };

  const requestBrowserNotes = async () => {
    if (typeof Notification === 'undefined') {
      toast(t('notifications.browserDenied'), 'info');
      return;
    }
    try {
      const perm = await Notification.requestPermission();
      setBrowserPerm(perm);
      if (perm === 'granted') {
        toast(t('notifications.browserOn'), 'success');
        try {
          new Notification('TRANSITIQ', { body: t('notifications.testBody') });
        } catch {
          /* ignore */
        }
      } else {
        toast(t('notifications.browserDenied'), 'info');
      }
    } catch {
      toast(t('notifications.browserDenied'), 'info');
    }
  };

  if (authLoading) {
    return <div className="page narrow-page"><div className="skeleton line w40" role="status" aria-label={t('general.loading')} /></div>;
  }

  if (!user) {
    return (
      <div className="page narrow-page">
        <div className="card empty-state">
          <UserIcon size={28} aria-hidden="true" />
          <h1>{t('profile.title')}</h1>
          <p>{t('profile.signInPrompt')}</p>
          <Link to="/auth" className="btn btn-primary">{t('nav.signIn')}</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="page narrow-page">
      <div className="page-head">
        <div>
          <h1><UserIcon size={26} aria-hidden="true" /> {t('profile.title')}</h1>
          <p className="section-sub">{user.name} · {user.email}</p>
        </div>
        <button type="button" className="btn btn-small btn-ghost" onClick={onOpenA11y}>
          <Settings2 size={15} aria-hidden="true" /> {t('nav.accessibility')}
        </button>
      </div>

      <div className="tabs" role="tablist" aria-label={t('profile.title')}>
        {TABS.map((tb) => (
          <button
            key={tb}
            type="button"
            role="tab"
            aria-selected={tab === tb}
            className={`tab ${tab === tb ? 'active' : ''}`}
            onClick={() => setTab(tb)}
          >
            {t(`profile.${tb === 'prefs' ? 'preferences' : tb === 'notifications' ? 'notifications' : tb === 'saved' ? 'saved' : tb === 'recent' ? 'recent' : 'account'}`)}
            {tb === 'notifications' && notes.some((n) => !n.read) ? ' •' : ''}
          </button>
        ))}
      </div>

      {tab === 'account' && (
        <section className="card" role="tabpanel" aria-label={t('profile.account')}>
          <h2 className="card-title">{t('profile.account')}</h2>
          <form className="form-stack" onSubmit={saveName}>
            <div className="field">
              <label htmlFor="profile-name" className="field-label">{t('profile.yourName')}</label>
              <input id="profile-name" type="text" value={name} onChange={(e) => setName(e.target.value)} maxLength={80} />
            </div>
            <div className="field">
              <span className="field-label">{t('auth.email')}</span>
              <p>{user.email}</p>
            </div>
            <div className="field">
              <span className="field-label">{t('profile.role')}</span>
              <p>{user.role === 'admin' ? t('auth.demoAdmin') : t('auth.demoUser')}</p>
            </div>
            <button type="submit" className="btn btn-primary" disabled={busy}>
              <Check size={16} aria-hidden="true" /> {t('profile.saveName')}
            </button>
          </form>
          <p className="muted small">{t('profile.accountNote')}</p>
        </section>
      )}

      {tab === 'prefs' && (
        <section className="card" role="tabpanel" aria-label={t('profile.preferences')}>
          <h2 className="card-title">{t('profile.plannerPrefs')}</h2>
          <div className="form-stack">
            <div className="field">
              <span className="field-label">{t('nav.language')}</span>
              <div><LanguageSelector /></div>
            </div>
            <fieldset className="option-group">
              <legend>{t('planner.modes')}</legend>
              <div className="check-grid">
                {MODE_OPTIONS.map((mode) => {
                  const cur = settings.modes || [];
                  const checked = cur.includes(mode);
                  return (
                    <label key={mode} className="check-item">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => {
                          const next = checked ? cur.filter((x) => x !== mode) : [...cur, mode];
                          updateSettings({ modes: next.length ? next : [mode] });
                        }}
                      />
                      {t(`planner.${MODE_KEYS[mode]}`)}
                    </label>
                  );
                })}
              </div>
            </fieldset>
            <div className="option-grid">
              <div className="field">
                <label htmlFor="pf-walk" className="field-label">{t('planner.maxWalking')}</label>
                <select id="pf-walk" value={settings.maxWalkingM} onChange={(e) => updateSettings({ maxWalkingM: Number(e.target.value) })}>
                  {[500, 1000, 1500, 2000, 3000, 5000, 10000].map((m) => (
                    <option key={m} value={m}>{m >= 1000 ? `${m / 1000} km` : `${m} m`}</option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label htmlFor="pf-tr" className="field-label">{t('planner.maxTransfers')}</label>
                <select id="pf-tr" value={settings.maxTransfers} onChange={(e) => updateSettings({ maxTransfers: Number(e.target.value) })}>
                  {[0, 1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
                </select>
              </div>
            </div>
            <div className="check-grid">
              <label className="check-item"><input type="checkbox" checked={settings.stepFree} onChange={(e) => updateSettings({ stepFree: e.target.checked })} /> {t('planner.stepFree')}</label>
              <label className="check-item"><input type="checkbox" checked={settings.avoidStairs} onChange={(e) => updateSettings({ avoidStairs: e.target.checked })} /> {t('planner.avoidStairs')}</label>
              <label className="check-item"><input type="checkbox" checked={settings.wheelchair} onChange={(e) => updateSettings({ wheelchair: e.target.checked })} /> {t('planner.wheelchair')}</label>
              <label className="check-item"><input type="checkbox" checked={settings.requireVerified} onChange={(e) => updateSettings({ requireVerified: e.target.checked })} /> {t('planner.verifiedOnly')}</label>
            </div>
            <h2 className="card-title">{t('profile.appPrefs')}</h2>
            <div className="check-grid">
              <label className="check-item"><input type="checkbox" checked={settings.voiceOutput} onChange={(e) => updateSettings({ voiceOutput: e.target.checked })} /> {t('profile.voiceOutput')}</label>
              <label className="check-item"><input type="checkbox" checked={settings.notifyDeparture} onChange={(e) => updateSettings({ notifyDeparture: e.target.checked })} /> {t('profile.notifyDeparture')}</label>
              <label className="check-item"><input type="checkbox" checked={settings.notifyDisruption} onChange={(e) => updateSettings({ notifyDisruption: e.target.checked })} /> {t('profile.notifyDisruption')}</label>
              <label className="check-item"><input type="checkbox" checked={settings.notifyAccessibility} onChange={(e) => updateSettings({ notifyAccessibility: e.target.checked })} /> {t('profile.notifyAccessibility')}</label>
            </div>
            <p className="muted small">{t('profile.prefsAutoSave')}</p>
            <div>
              <button type="button" className="btn btn-ghost" onClick={onOpenA11y}>
                <Settings2 size={16} aria-hidden="true" /> {t('a11y.title')}
              </button>
            </div>
          </div>
        </section>
      )}

      {tab === 'saved' && (
        <section className="card" role="tabpanel" aria-label={t('profile.saved')}>
          <h2 className="card-title"><Save size={18} aria-hidden="true" /> {t('profile.saved')}</h2>
          {savedOffline && <div className="alert alert-warn">{t('general.offlineCached')}</div>}
          {savedLoading && <div className="skeleton line w100" role="status" aria-label={t('general.loading')} />}
          {!savedLoading && saved.length === 0 && <p className="muted">{t('profile.savedEmpty')}</p>}
          <div className="saved-list">
            {saved.map((item) => (
              <article key={item.id} className="saved-item">
                <div>
                  <strong>{item.name}</strong>
                  <p className="small muted">
                    {item.source?.name} → {item.destination?.name} · {formatDateTime(item.created_at, i18n.language)}
                  </p>
                  {item.route?.metrics && (
                    <p className="small">
                      {formatDuration(item.route.metrics.duration_min)} · {item.route.metrics.fare ? `₹${item.route.metrics.fare}` : t('route.free')} ·{' '}
                      {item.route.metrics.transfers} {t('route.transfers')} · {t(`route.${ACCESS_STATUS_KEY[item.route.accessibility?.status] || 'unknown'}`)}
                    </p>
                  )}
                </div>
                <div className="row gap wrap">
                  <button type="button" className="btn btn-small btn-primary" onClick={() => navigate(plannerLink(item.source, item.destination))}>
                    <RouteIcon size={14} aria-hidden="true" /> {t('profile.openInPlanner')}
                  </button>
                  <button type="button" className="btn btn-small btn-ghost" onClick={() => deleteSaved(item.id)}>
                    <Trash2 size={14} aria-hidden="true" /> {t('profile.delete')}
                  </button>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {tab === 'recent' && (
        <section className="card" role="tabpanel" aria-label={t('profile.recent')}>
          <div className="list-head">
            <h2 className="card-title"><Clock size={18} aria-hidden="true" /> {t('profile.recent')}</h2>
            {history.length > 0 && (
              <button type="button" className="btn btn-small btn-ghost" onClick={clearHistory}>{t('profile.clearHistory')}</button>
            )}
          </div>
          {history.length === 0 && <p className="muted">{t('profile.recentEmpty')}</p>}
          <div className="saved-list">
            {history.map((h) => (
              <article key={h.id} className="saved-item">
                <div>
                  <strong>{h.source?.name} → {h.destination?.name}</strong>
                  <p className="small muted">{formatDateTime(h.created_at, i18n.language)} · {t('planner.resultsCount', { count: h.result_count || 0 })}</p>
                </div>
                {h.source && h.destination && (
                  <button type="button" className="btn btn-small btn-ghost" onClick={() => navigate(plannerLink(h.source, h.destination))}>
                    <RouteIcon size={14} aria-hidden="true" /> {t('profile.openInPlanner')}
                  </button>
                )}
              </article>
            ))}
          </div>
          <p className="muted small">{t('profile.privacyNote')}</p>
        </section>
      )}

      {tab === 'notifications' && (
        <section className="card" role="tabpanel" aria-label={t('profile.notifications')}>
          <div className="list-head">
            <h2 className="card-title"><Bell size={18} aria-hidden="true" /> {t('profile.notifications')}</h2>
            <div className="row gap wrap">
              <button type="button" className="btn btn-small btn-ghost" onClick={readAll}>{t('notifications.markAllRead')}</button>
              <button type="button" className="btn btn-small btn-ghost" onClick={clearNotes}>{t('notifications.clearAll')}</button>
            </div>
          </div>
          <div className="browser-note">
            <p className="small">
              <BellRing size={15} aria-hidden="true" />{' '}
              {browserPerm === 'granted' ? t('notifications.browserOn') : browserPerm === 'denied' ? t('notifications.browserDenied') : t('notifications.browserOff')}
            </p>
            {browserPerm !== 'granted' && browserPerm !== 'denied' && browserPerm !== 'unsupported' && (
              <button type="button" className="btn btn-small btn-ghost" onClick={requestBrowserNotes}>{t('notifications.enableBrowser')}</button>
            )}
            <p className="muted small">{t('notifications.whileOpenNote')}</p>
          </div>
          {notes.length === 0 && <p className="muted">{t('notifications.empty')}</p>}
          <ul className="notes-list">
            {notes.map((n) => (
              <li key={n.id} className={`saved-item ${n.read ? '' : 'unread'}`}>
                <div>
                  <strong>{n.title}</strong>
                  <p className="small">{n.body}</p>
                  <p className="small muted"><MapPin size={12} aria-hidden="true" /> {formatDateTime(n.created_at, i18n.language)}</p>
                </div>
                {!n.read && (
                  <button type="button" className="btn btn-small btn-ghost" onClick={() => readNote(n.id)}>
                    <Check size={14} aria-hidden="true" /> {t('notifications.markRead')}
                  </button>
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
