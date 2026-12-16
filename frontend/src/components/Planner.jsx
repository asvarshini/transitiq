import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  AlertCircle, ArrowUpDown, CheckCircle2, ChevronDown, ChevronUp, Loader2, RefreshCw, Search, SlidersHorizontal, TriangleAlert,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useSettings } from '../context/SettingsContext';
import { useToast } from '../context/ToastContext';
import LocationInput from './LocationInput';
import MapView from './MapView';
import Modal from './Modal';
import RouteCard from './RouteCard';
import RouteDetailModal from './RouteDetailModal';
import VoiceButton from './VoiceButton';
import { ACCESS_STATUS_KEY, decodePlace, formatClock, formatDateTime, formatDuration, MODE_KEYS, shareUrlFor, todayInputValue, defaultDepartureTime } from '../utils';

const MODE_OPTIONS = ['bus', 'city_bus', 'metro', 'train'];
const WALK_OPTIONS = [500, 1000, 1500, 2000, 3000, 5000, 10000];
const TRANSFER_OPTIONS = [0, 1, 2, 3, 4, 5];
const EXAMPLES = [
  { source: { name: 'Bengaluru', lat: 12.9716, lon: 77.5946 }, destination: { name: 'Mysuru', lat: 12.2958, lon: 76.6394 } },
  { source: { name: 'Majestic (Kempegowda Bus Station)', lat: 12.9775, lon: 77.5720 }, destination: { name: 'Whitefield', lat: 12.9900, lon: 77.7580 } },
  { source: { name: 'Mysuru Palace', lat: 12.3052, lon: 76.6551 }, destination: { name: 'Chamundi Hills', lat: 12.2720, lon: 76.6700 } },
  { source: { name: 'Mangaluru', lat: 12.9141, lon: 74.8560 }, destination: { name: 'Udupi', lat: 13.3409, lon: 74.7421 } },
];

const EMPTY_FILTERS = { mode: 'all', maxFare: '', maxDuration: '', maxTransfers: 'all', verifiedOnly: false };

export default function Planner() {
  const { t, i18n } = useTranslation();
  const { settings, updateSettings } = useSettings();
  const { user } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();

  const [source, setSource] = useState(null);
  const [destination, setDestination] = useState(null);
  const [date, setDate] = useState(todayInputValue());
  const [time, setTime] = useState(defaultDepartureTime());
  const [arriveBy, setArriveBy] = useState('');
  const [showOptions, setShowOptions] = useState(false);
  const [formError, setFormError] = useState(null);
  const [pickTarget, setPickTarget] = useState(null);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [staleAt, setStaleAt] = useState(null);
  const [selectedId, setSelectedId] = useState(null);
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [compareIds, setCompareIds] = useState([]);
  const [compareOpen, setCompareOpen] = useState(false);
  const [detailRoute, setDetailRoute] = useState(null);
  const [savedRouteIds, setSavedRouteIds] = useState([]);
  const [recovery, setRecovery] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [reports, setReports] = useState([]);
  const [online, setOnline] = useState(typeof navigator === 'undefined' ? true : navigator.onLine);
  const didInit = useRef(false);

  const prefsPayload = useCallback(() => ({
    modes: settings.modes,
    budget: settings.budget === '' || settings.budget === null ? null : Number(settings.budget),
    max_walking_m: Number(settings.maxWalkingM),
    max_transfers: Number(settings.maxTransfers),
    wheelchair: settings.wheelchair,
    step_free: settings.stepFree,
    avoid_stairs: settings.avoidStairs,
    require_verified_accessible: settings.requireVerified,
  }), [settings]);

  useEffect(() => {
    const up = () => setOnline(true);
    const down = () => setOnline(false);
    window.addEventListener('online', up);
    window.addEventListener('offline', down);
    return () => {
      window.removeEventListener('online', up);
      window.removeEventListener('offline', down);
    };
  }, []);

  useEffect(() => {
    api.alerts.list().then((r) => setAlerts(r.items || [])).catch(() => {});
    api.reports.list({ limit: 50 }).then((r) => setReports(r.items || [])).catch(() => {});
  }, []);

  const runPlan = useCallback(async (srcArg = source, dstArg = destination, opts = {}) => {
    if (!srcArg || !dstArg) {
      setFormError(t('planner.required'));
      return;
    }
    setFormError(null);
    setError(null);
    setStaleAt(null);
    if (typeof navigator !== 'undefined' && !navigator.onLine) {
      try {
        const cached = JSON.parse(localStorage.getItem('transitiq.lastPlan') || 'null');
        if (cached?.result && cached?.source?.name === srcArg.name && cached?.destination?.name === dstArg.name) {
          setResult(cached.result);
          setSelectedId(cached.result.routes?.[0]?.id || null);
          setCompareIds([]);
          setStaleAt(cached.savedAt);
          return;
        }
      } catch {
        /* ignore cache errors */
      }
      setError(t('general.offline'));
      return;
    }
    setLoading(true);
    const departAt = opts.departOverride || `${date}T${time}`;
    const arriveByValue = opts.arriveByOverride !== undefined ? opts.arriveByOverride : arriveBy;
    const payload = {
      source: { name: srcArg.name, lat: srcArg.lat, lon: srcArg.lon },
      destination: { name: dstArg.name, lat: dstArg.lat, lon: dstArg.lon },
      depart_at: departAt,
      arrive_by: arriveByValue ? `${date}T${arriveByValue}` : undefined,
      preferences: prefsPayload(),
    };
    try {
      const data = await api.journeys.plan(payload);
      setResult(data);
      setSelectedId(data.routes?.[0]?.id || null);
      setCompareIds([]);
      setFilters(EMPTY_FILTERS);
      setSavedRouteIds([]);
      try {
        localStorage.setItem('transitiq.lastPlan', JSON.stringify({
          savedAt: new Date().toISOString(), source: srcArg, destination: dstArg, result: data,
        }));
        const recent = JSON.parse(localStorage.getItem('transitiq.recentSearches') || '[]');
        const item = { source: srcArg, destination: dstArg, at: new Date().toISOString(), count: data.routes?.length || 0 };
        const next = [item, ...recent.filter((r) => !(r.source?.name === srcArg.name && r.destination?.name === dstArg.name))].slice(0, 8);
        localStorage.setItem('transitiq.recentSearches', JSON.stringify(next));
      } catch {
        /* storage may be full or disabled */
      }
      setTimeout(() => {
        const el = document.getElementById('planner-results');
        if (el) el.scrollIntoView({ behavior: settings.reducedMotion ? 'auto' : 'smooth', block: 'start' });
      }, 80);
    } catch (e) {
      if (e.status === 0) setError(t('general.offline'));
      else if (e.status === 429) setError(t('general.rateLimited'));
      else setError(e.message || t('general.error'));
    } finally {
      setLoading(false);
    }
  }, [source, destination, date, time, arriveBy, prefsPayload, t, settings.reducedMotion]);

  // Prefill from shared link
  useEffect(() => {
    if (didInit.current) return;
    didInit.current = true;
    const params = new URLSearchParams(location.search);
    const s = decodePlace(params.get('s'));
    const d = decodePlace(params.get('d'));
    const tParam = params.get('t');
    const validT = tParam && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(tParam);
    if (s) setSource(s);
    if (d) setDestination(d);
    if (validT) {
      setDate(tParam.slice(0, 10));
      setTime(tParam.slice(11, 16));
    }
    if (s && d && params.get('go')) {
      runPlan(s, d, { departOverride: validT ? tParam : undefined, arriveByOverride: '' });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const swap = () => {
    setSource(destination);
    setDestination(source);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    runPlan();
  };

  const handleMapPick = async (lat, lon) => {
    if (lat == null || lon == null) {
      setPickTarget(null);
      return;
    }
    const target = pickTarget;
    if (!target) return;
    let place;
    try {
      const rev = await api.locations.reverse(lat, lon);
      place = { name: rev.name, lat, lon, district: rev.district };
    } catch {
      place = { name: `${lat.toFixed(4)}, ${lon.toFixed(4)}`, lat, lon };
    }
    if (target === 'source') setSource(place);
    else setDestination(place);
    setPickTarget(null);
    toast(t('planner.pickedOnMap', { place: place.name }), 'success');
  };

  const handleVoicePlan = async (text) => {
    if (!text) return;
    try {
      const res = await api.assistant.chat({ message: text, language: settings.language, context: {} });
      const src = res.context?.source;
      const dst = res.context?.destination;
      if (src) setSource(src);
      if (dst) setDestination(dst);
      if (res.plan && (res.plan.routes?.length || res.plan.message)) {
        setResult(res.plan);
        setSelectedId(res.plan.routes?.[0]?.id || null);
        setCompareIds([]);
        setFilters(EMPTY_FILTERS);
        const dep = res.plan.query?.depart_at;
        if (dep && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(dep)) {
          setDate(dep.slice(0, 10));
          setTime(dep.slice(11, 16));
        }
        if (!res.plan.routes?.length && res.plan.message) toast(res.plan.message, 'info', 6000);
      } else {
        toast(res.reply, 'info', 6000);
      }
    } catch {
      toast(t('general.voicePlanError'), 'error');
    }
  };

  const filteredRoutes = useMemo(() => {
    const routes = result?.routes || [];
    return routes
      .filter((r) => {
        if (filters.mode !== 'all' && !(r.modes || []).includes(filters.mode)) return false;
        if (filters.maxFare !== '' && r.metrics.fare > Number(filters.maxFare)) return false;
        if (filters.maxDuration !== '' && r.metrics.duration_min > Number(filters.maxDuration)) return false;
        if (filters.maxTransfers !== 'all' && r.metrics.transfers > Number(filters.maxTransfers)) return false;
        if (filters.verifiedOnly && r.accessibility?.status !== 'verified_accessible') return false;
        return true;
      })
      .map((r, idx) => ({ ...r, optionIndex: idx + 1 }));
  }, [result, filters]);

  const filteredById = useMemo(() => new Map(filteredRoutes.map((r) => [r.id, r])), [filteredRoutes]);
  const selectedRoute = selectedId ? filteredById.get(selectedId) : null;

  const selectRoute = (routeOrId) => {
    const id = typeof routeOrId === 'string' ? routeOrId : routeOrId.id;
    setSelectedId(id);
    if (typeof routeOrId !== 'string') {
      const el = document.getElementById(`route-card-${id}`);
      if (el) el.scrollIntoView({ behavior: settings.reducedMotion ? 'auto' : 'smooth', block: 'nearest' });
    }
  };

  const toggleCompare = (route) => {
    setCompareIds((prev) => {
      if (prev.includes(route.id)) return prev.filter((x) => x !== route.id);
      if (prev.length >= 3) {
        toast(t('planner.compareMax'), 'info');
        return prev;
      }
      return [...prev, route.id];
    });
  };

  const handleSave = async (route) => {
    if (!user) {
      toast(t('route.signInToSave'), 'info', 4500);
      navigate('/auth');
      return;
    }
    try {
      await api.saved.create({
        name: `${source?.name || route.source?.name} → ${destination?.name || route.destination?.name}`,
        source: { name: source.name, lat: source.lat, lon: source.lon },
        destination: { name: destination.name, lat: destination.lat, lon: destination.lon },
        route,
      });
      setSavedRouteIds((prev) => [...prev, route.id]);
      toast(t('route.savedToast'), 'success');
    } catch (e) {
      toast(e.message || t('general.error'), 'error');
    }
  };

  const handleShare = async (route) => {
    const src = source || route.source;
    const dst = destination || route.destination;
    if (!src || !dst) return;
    const url = shareUrlFor(src, dst, result?.query?.depart_at || `${date}T${time}`);
    const text = `${src.name} → ${dst.name} · ${formatDuration(route.metrics.duration_min)} · ${route.metrics.fare ? `₹${route.metrics.fare}` : t('route.free')}`;
    try {
      if (navigator.share) {
        await navigator.share({ title: 'TRANSITIQ journey', text, url });
        return;
      }
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(url);
        toast(t('route.linkCopied'), 'success');
        return;
      }
      window.prompt(t('route.share'), url);
    } catch {
      /* user cancelled share */
    }
  };

  const openRecovery = async (route) => {
    setRecovery({ route, loading: true, data: null, error: null });
    try {
      const data = await api.journeys.recover({
        route,
        depart_at: result?.query?.depart_at || `${date}T${time}`,
        preferences: prefsPayload(),
      });
      setRecovery({ route, loading: false, data, error: null });
    } catch (e) {
      setRecovery({ route, loading: false, data: null, error: e.message || t('general.error') });
    }
  };

  const useRecoveredRoute = (alt) => {
    setResult((prev) => {
      if (!prev) return prev;
      const rest = (prev.routes || []).filter((r) => r.id !== alt.id);
      return { ...prev, routes: [alt, ...rest] };
    });
    setSelectedId(alt.id);
    setRecovery(null);
    setFilters(EMPTY_FILTERS);
    toast(t('disruptions.routeSelected'), 'success');
  };

  const compareRoutes = compareIds.map((id) => filteredById.get(id)).filter(Boolean);
  const showEmpty = !result && !loading && !error;

  const setPref = (patch) => updateSettings(patch);
  const toggleMode = (mode) => {
    const cur = settings.modes || [];
    const next = cur.includes(mode) ? cur.filter((m) => m !== mode) : [...cur, mode];
    setPref({ modes: next.length ? next : [mode] });
  };

  return (
    <section id="planner" className="planner-shell" aria-labelledby="planner-title">
      <div className="section-head">
        <div>
          <h2 id="planner-title" className="section-title">{t('planner.title')}</h2>
          <p className="section-sub">{t('planner.subtitle')}</p>
        </div>
        <VoiceButton onTranscript={handleVoicePlan} label={t('planner.voicePlan')} className="voice-hero" />
      </div>

      {!online && (
        <div className="alert alert-warn" role="status">
          {t('general.offline')}
        </div>
      )}

      <form className="planner-form card" onSubmit={handleSubmit} noValidate>
        <div className="planner-locations">
          <LocationInput
            id="source-input"
            label={t('planner.source')}
            value={source}
            onChange={(v) => { setSource(v); setFormError(null); }}
            placeholder={t('planner.sourcePlaceholder')}
            onPickOnMap={() => setPickTarget(pickTarget === 'source' ? null : 'source')}
            pickActive={pickTarget === 'source'}
          />
          <button type="button" className="swap-btn" onClick={swap} aria-label={t('planner.swap')} title={t('planner.swap')}>
            <ArrowUpDown size={18} aria-hidden="true" />
          </button>
          <LocationInput
            id="dest-input"
            label={t('planner.destination')}
            value={destination}
            onChange={(v) => { setDestination(v); setFormError(null); }}
            placeholder={t('planner.destinationPlaceholder')}
            onPickOnMap={() => setPickTarget(pickTarget === 'dest' ? null : 'dest')}
            pickActive={pickTarget === 'dest'}
            icon="target"
          />
        </div>

        <div className="planner-row">
          <div className="field">
            <label htmlFor="depart-date" className="field-label">{t('planner.date')}</label>
            <input id="depart-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="depart-time" className="field-label">{t('planner.time')}</label>
            <input id="depart-time" type="time" value={time} onChange={(e) => setTime(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="arrive-by" className="field-label">{t('planner.arriveBy')}</label>
            <input id="arrive-by" type="time" value={arriveBy} onChange={(e) => setArriveBy(e.target.value)} />
          </div>
          <div className="planner-buttons">
            <button type="submit" className="btn btn-primary btn-lg" disabled={loading}>
              {loading ? <Loader2 size={18} className="spin" aria-hidden="true" /> : result ? <RefreshCw size={18} aria-hidden="true" /> : <Search size={18} aria-hidden="true" />}
              {result ? t('planner.recalculate') : t('planner.findRoutes')}
            </button>
            <button
              type="button"
              className="btn btn-ghost"
              aria-expanded={showOptions}
              aria-controls="planner-options"
              onClick={() => setShowOptions((v) => !v)}
            >
              <SlidersHorizontal size={17} aria-hidden="true" /> {t('planner.options')}
              {showOptions ? <ChevronUp size={16} aria-hidden="true" /> : <ChevronDown size={16} aria-hidden="true" />}
            </button>
          </div>
        </div>

        {formError && <p className="form-error" role="alert">{formError}</p>}
        {pickTarget && (
          <p className="pick-hint" role="status">
            {t(pickTarget === 'source' ? 'planner.pickSourceHint' : 'planner.pickDestHint')}
          </p>
        )}

        <AnimatePresence initial={false}>
          {showOptions && (
            <motion.div
              id="planner-options"
              className="planner-options"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: 'auto', opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.2 }}
              style={{ overflow: 'hidden' }}
            >
              <fieldset className="option-group">
                <legend>{t('planner.modes')}</legend>
                <div className="check-grid">
                  {MODE_OPTIONS.map((mode) => (
                    <label key={mode} className="check-item">
                      <input type="checkbox" checked={(settings.modes || []).includes(mode)} onChange={() => toggleMode(mode)} />
                      {t(`planner.${MODE_KEYS[mode]}`)}
                    </label>
                  ))}
                </div>
              </fieldset>

              <div className="option-grid">
                <div className="field">
                  <label htmlFor="opt-budget" className="field-label">{t('planner.budget')}</label>
                  <input
                    id="opt-budget"
                    type="number"
                    min="0"
                    step="10"
                    inputMode="numeric"
                    value={settings.budget}
                    onChange={(e) => setPref({ budget: e.target.value })}
                    placeholder="—"
                  />
                </div>
                <div className="field">
                  <label htmlFor="opt-walking" className="field-label">{t('planner.maxWalking')}</label>
                  <select id="opt-walking" value={settings.maxWalkingM} onChange={(e) => setPref({ maxWalkingM: Number(e.target.value) })}>
                    {WALK_OPTIONS.map((m) => (
                      <option key={m} value={m}>{m >= 1000 ? `${m / 1000} km` : `${m} m`}</option>
                    ))}
                  </select>
                </div>
                <div className="field">
                  <label htmlFor="opt-transfers" className="field-label">{t('planner.maxTransfers')}</label>
                  <select id="opt-transfers" value={settings.maxTransfers} onChange={(e) => setPref({ maxTransfers: Number(e.target.value) })}>
                    {TRANSFER_OPTIONS.map((n) => (
                      <option key={n} value={n}>{n}</option>
                    ))}
                  </select>
                </div>
              </div>

              <fieldset className="option-group">
                <legend>{t('planner.accessibilityNeeds')}</legend>
                <div className="check-grid">
                  <label className="check-item">
                    <input type="checkbox" checked={settings.stepFree} onChange={(e) => setPref({ stepFree: e.target.checked })} />
                    {t('planner.stepFree')}
                  </label>
                  <label className="check-item">
                    <input type="checkbox" checked={settings.avoidStairs} onChange={(e) => setPref({ avoidStairs: e.target.checked })} />
                    {t('planner.avoidStairs')}
                  </label>
                  <label className="check-item">
                    <input type="checkbox" checked={settings.wheelchair} onChange={(e) => setPref({ wheelchair: e.target.checked })} />
                    {t('planner.wheelchair')}
                  </label>
                  <label className="check-item">
                    <input type="checkbox" checked={settings.requireVerified} onChange={(e) => setPref({ requireVerified: e.target.checked })} />
                    {t('planner.verifiedOnly')}
                  </label>
                </div>
                <p className="muted small">{t('planner.accessNote')}</p>
              </fieldset>
            </motion.div>
          )}
        </AnimatePresence>
      </form>

      <div className="planner-layout">
        <div className="planner-results" id="planner-results" aria-live="polite">
          {staleAt && (
            <div className="alert alert-warn" role="status">
              {t('general.stale', { time: formatDateTime(staleAt, i18n.language) })}
            </div>
          )}
          {error && (
            <div className="alert alert-error" role="alert">
              <AlertCircle size={18} aria-hidden="true" />
              <span>{error}</span>
              <button type="button" className="btn btn-small btn-ghost" onClick={() => runPlan()}>{t('general.retry')}</button>
            </div>
          )}

          {showEmpty && (
            <div className="empty-state card">
              <h3>{t('planner.emptyTitle')}</h3>
              <p>{t('planner.emptyText')}</p>
              <div className="example-row">
                {EXAMPLES.map((ex, idx) => (
                  <button
                    key={idx}
                    type="button"
                    className="btn btn-small btn-ghost"
                    onClick={() => {
                      setSource(ex.source);
                      setDestination(ex.destination);
                      runPlan(ex.source, ex.destination);
                    }}
                  >
                    {ex.source.name} → {ex.destination.name}
                  </button>
                ))}
              </div>
              <p className="muted small">{t('planner.dataNote')}</p>
            </div>
          )}

          {loading && (
            <div className="skeleton-list" role="status" aria-label={t('general.loading')}>
              {[0, 1, 2].map((i) => (
                <div key={i} className="route-card skeleton-card">
                  <div className="skeleton line w40" />
                  <div className="skeleton line w70" />
                  <div className="skeleton line w100" />
                  <div className="skeleton line w60" />
                </div>
              ))}
            </div>
          )}

          {result && !loading && (
            <>
              <div className="results-head">
                <div>
                  <h3>{t('planner.resultsTitle')}</h3>
                  <p className="muted small">
                    {result.routes?.length ? t('planner.resultsCount', { count: result.routes.length }) : ''}
                    {' · '}
                    {t('planner.dataNote')}
                  </p>
                </div>
              </div>

              {result.routes?.length > 0 ? (
                <>
                  {result.accessibility_notice && (
                    <div className="alert alert-info" role="status">
                      <TriangleAlert size={17} aria-hidden="true" /> <span>{result.accessibility_notice}</span>
                    </div>
                  )}

                  <div className="filter-bar card" role="group" aria-label={t('planner.filters')}>
                    <div className="field">
                      <label htmlFor="f-mode">{t('planner.filterMode')}</label>
                      <select id="f-mode" value={filters.mode} onChange={(e) => setFilters((f) => ({ ...f, mode: e.target.value }))}>
                        <option value="all">{t('planner.all')}</option>
                        {['metro', 'train', 'bus', 'city_bus', 'walking'].map((m) => (
                          <option key={m} value={m}>{t(`planner.${MODE_KEYS[m]}`)}</option>
                        ))}
                      </select>
                    </div>
                    <div className="field">
                      <label htmlFor="f-fare">{t('planner.filterMaxFare')}</label>
                      <input id="f-fare" type="number" min="0" value={filters.maxFare} onChange={(e) => setFilters((f) => ({ ...f, maxFare: e.target.value }))} placeholder="—" />
                    </div>
                    <div className="field">
                      <label htmlFor="f-dur">{t('planner.filterMaxDuration')}</label>
                      <input id="f-dur" type="number" min="0" value={filters.maxDuration} onChange={(e) => setFilters((f) => ({ ...f, maxDuration: e.target.value }))} placeholder="—" />
                    </div>
                    <div className="field">
                      <label htmlFor="f-tr">{t('planner.filterMaxTransfers')}</label>
                      <select id="f-tr" value={filters.maxTransfers} onChange={(e) => setFilters((f) => ({ ...f, maxTransfers: e.target.value }))}>
                        <option value="all">{t('planner.all')}</option>
                        {TRANSFER_OPTIONS.map((n) => <option key={n} value={n}>{n}</option>)}
                      </select>
                    </div>
                    <label className="check-item filter-check">
                      <input type="checkbox" checked={filters.verifiedOnly} onChange={(e) => setFilters((f) => ({ ...f, verifiedOnly: e.target.checked }))} />
                      {t('planner.filterVerified')}
                    </label>
                    <button type="button" className="btn btn-small btn-ghost" onClick={() => setFilters(EMPTY_FILTERS)}>{t('planner.resetFilters')}</button>
                  </div>

                  {filteredRoutes.length === 0 ? (
                    <div className="empty-state card small">
                      <h3>{t('planner.noFiltered')}</h3>
                      <button type="button" className="btn btn-small btn-primary" onClick={() => setFilters(EMPTY_FILTERS)}>{t('planner.resetFilters')}</button>
                    </div>
                  ) : (
                    <div className="route-list">
                      {filteredRoutes.map((route) => (
                        <RouteCard
                          key={route.id}
                          route={route}
                          selected={route.id === selectedId}
                          onSelect={selectRoute}
                          onDetails={setDetailRoute}
                          onSave={handleSave}
                          onShare={handleShare}
                          saved={savedRouteIds.includes(route.id)}
                          compareChecked={compareIds.includes(route.id)}
                          onCompareToggle={toggleCompare}
                          onCheckDisruptions={openRecovery}
                        />
                      ))}
                    </div>
                  )}

                  {compareRoutes.length >= 2 && (
                    <div className="compare-bar">
                      <button type="button" className="btn btn-primary" onClick={() => setCompareOpen(true)}>
                        {t('route.compare')} ({compareRoutes.length})
                      </button>
                    </div>
                  )}
                </>
              ) : (
                <div className="empty-state card" role="status">
                  <AlertCircle size={28} aria-hidden="true" />
                  <h3>{t('planner.noResults')}</h3>
                  <p>{result.message || t('planner.noResultsText')}</p>
                  <p className="muted small">{t('planner.dataNote')}</p>
                </div>
              )}
            </>
          )}
        </div>

        <aside className="planner-map" aria-label={t('planner.mapTitle')}>
          <MapView
            routes={filteredRoutes}
            selectedRouteId={selectedId}
            onSelectRoute={selectRoute}
            source={source}
            destination={destination}
            alerts={alerts}
            reports={reports}
            pickMode={Boolean(pickTarget)}
            onMapPick={handleMapPick}
            height={500}
            fitKeyExtra={`${result?.search_id || ''}`}
          />
          <p className="muted tiny map-note">{t('planner.mapNote')}</p>
        </aside>
      </div>

      <RouteDetailModal
        open={Boolean(detailRoute)}
        onClose={() => setDetailRoute(null)}
        route={detailRoute}
        saved={savedRouteIds.includes(detailRoute?.id)}
        onSave={handleSave}
        onShare={handleShare}
        onCheckDisruptions={(r) => {
          setDetailRoute(null);
          openRecovery(r);
        }}
      />

      <Modal open={compareOpen} onClose={() => setCompareOpen(false)} title={t('route.compareTitle')} wide>
        <div className="compare-scroll">
          <table className="compare-table">
            <thead>
              <tr>
                <th scope="col">{t('route.compareMetric')}</th>
                {compareRoutes.map((r, idx) => (
                  <th key={r.id} scope="col">
                    {t('route.optionN', { n: idx + 1 })}
                    <button type="button" className="btn btn-small btn-ghost compare-use" onClick={() => { selectRoute(r.id); setCompareOpen(false); }}>
                      {t('route.showOnMap')}
                    </button>
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              <tr><th scope="row">{t('route.duration')}</th>{compareRoutes.map((r) => <td key={r.id}>{formatDuration(r.metrics.duration_min)}</td>)}</tr>
              <tr><th scope="row">{t('route.fare')}</th>{compareRoutes.map((r) => <td key={r.id}>{r.metrics.fare ? `₹${r.metrics.fare}` : t('route.free')}</td>)}</tr>
              <tr><th scope="row">{t('route.walking')}</th>{compareRoutes.map((r) => <td key={r.id}>{r.metrics.walking_m} m</td>)}</tr>
              <tr><th scope="row">{t('route.waiting')}</th>{compareRoutes.map((r) => <td key={r.id}>{r.metrics.waiting_min} min</td>)}</tr>
              <tr><th scope="row">{t('route.transfers')}</th>{compareRoutes.map((r) => <td key={r.id}>{r.metrics.transfers}</td>)}</tr>
              <tr><th scope="row">{t('route.depart')} / {t('route.arrive')}</th>{compareRoutes.map((r) => <td key={r.id}>{formatClock(r.metrics.depart)} – {formatClock(r.metrics.arrive)}</td>)}</tr>
              <tr><th scope="row">{t('route.accessibility')}</th>{compareRoutes.map((r) => <td key={r.id}>{t(`route.${ACCESS_STATUS_KEY[r.accessibility?.status] || 'unknown'}`)}</td>)}</tr>
              <tr><th scope="row">{t('route.dataSource')}</th>{compareRoutes.map((r) => <td key={r.id} className="small">{r.data_source}</td>)}</tr>
            </tbody>
          </table>
        </div>
      </Modal>

      <Modal
        open={Boolean(recovery)}
        onClose={() => setRecovery(null)}
        title={t('disruptions.title')}
        wide
      >
        {recovery?.loading && (
          <div className="loc-status" role="status">
            <span className="spinner small" aria-hidden="true" /> {t('disruptions.checking')}
          </div>
        )}
        {recovery?.error && <div className="alert alert-error" role="alert">{recovery.error}</div>}
        {recovery?.data && (
          <div className="recovery">
            <div className="notice-box">
              <TriangleAlert size={18} aria-hidden="true" />
              <p className="small">{t('disruptions.note')}</p>
            </div>
            {recovery.data.disruptions?.length > 0 ? (
              <ul className="disruption-list">
                {recovery.data.disruptions.map((d) => (
                  <li key={d.id} className="disruption-item">
                    <strong>{d.title}</strong>
                    <p className="small">{d.description}</p>
                    <span className="chip subtle">{d.label}</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p><CheckCircle2 size={16} aria-hidden="true" /> {t('disruptions.none')}</p>
            )}
            <h3 className="section-h">{t('disruptions.alternatives')}</h3>
            {recovery.data.alternatives?.length ? (
              <div className="route-list">
                {recovery.data.alternatives.map((alt, idx) => (
                  <div key={alt.id} className="recovery-alt">
                    <RouteCard route={{ ...alt, optionIndex: idx + 1 }} compact onDetails={() => { setRecovery(null); setDetailRoute(alt); }} />
                    <button type="button" className="btn btn-primary btn-small" onClick={() => useRecoveredRoute(alt)}>
                      {t('disruptions.useRoute')}
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p>{recovery.data.message || t('planner.noFiltered')}</p>
            )}
          </div>
        )}
      </Modal>
    </section>
  );
}
