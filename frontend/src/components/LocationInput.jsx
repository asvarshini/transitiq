import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Crosshair, MapPin, MapPinned, Search, Star, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import VoiceButton from './VoiceButton';

const RECENT_KEY = 'transitiq.recentPlaces';

function readRecent() {
  try {
    const parsed = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]');
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function rememberPlace(place) {
  try {
    const list = [place, ...readRecent().filter((p) => p.name !== place.name)].slice(0, 8);
    localStorage.setItem(RECENT_KEY, JSON.stringify(list));
  } catch {
    /* ignore */
  }
}

export default function LocationInput({
  id,
  label,
  value,
  onChange,
  placeholder,
  onPickOnMap,
  pickActive = false,
  icon = 'pin',
}) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const { toast } = useToast();
  const [query, setQuery] = useState(value?.name || '');
  const [open, setOpen] = useState(false);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [active, setActive] = useState(-1);
  const [recent, setRecent] = useState([]);
  const [favs, setFavs] = useState([]);
  const seqRef = useRef(0);
  const wrapRef = useRef(null);
  const debounceRef = useRef(null);
  const listId = `${id}-listbox`;

  useEffect(() => {
    setQuery(value?.name || '');
  }, [value?.name]);

  useEffect(() => {
    const onDoc = (e) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target)) setOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    return () => document.removeEventListener('mousedown', onDoc);
  }, []);

  useEffect(() => {
    if (!open) return;
    if (!query.trim()) {
      setRecent(readRecent());
      if (user) {
        api.favourites
          .list()
          .then((res) => setFavs(res.items || []))
          .catch(() => setFavs([]));
      } else {
        setFavs([]);
      }
    }
  }, [open, user, query]);

  const choose = useCallback((place) => {
    if (!place) return;
    onChange({ name: place.name, lat: place.lat, lon: place.lon, city: place.city, district: place.district });
    rememberPlace({ name: place.name, lat: place.lat, lon: place.lon, city: place.city, district: place.district });
    setQuery(place.name);
    setOpen(false);
    setActive(-1);
  }, [onChange]);

  const runSearch = useCallback(async (q) => {
    const seq = ++seqRef.current;
    const text = q.trim();
    if (text.length < 2) {
      setResults([]);
      setLoading(false);
      setError(null);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.locations.search(text, 8);
      if (seq !== seqRef.current) return;
      setResults(res.results || []);
    } catch {
      if (seq === seqRef.current) {
        setError(t('general.searchError'));
        setResults([]);
      }
    } finally {
      if (seq === seqRef.current) setLoading(false);
    }
  }, [t]);

  const handleInput = (e) => {
    const q = e.target.value;
    setQuery(q);
    setOpen(true);
    setActive(-1);
    if (value) onChange(null);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => runSearch(q), 280);
  };

  const handleVoice = async (text) => {
    setQuery(text);
    setOpen(true);
    setLoading(true);
    try {
      const res = await api.locations.search(text, 5);
      const list = res.results || [];
      setResults(list);
      if (list.length) choose(list[0]);
      else setError(t('general.noResults'));
    } catch {
      setError(t('general.searchError'));
    } finally {
      setLoading(false);
    }
  };

  const useCurrentLocation = () => {
    if (!navigator.geolocation) {
      toast(t('general.locationError'), 'error');
      return;
    }
    setLoading(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const place = await api.locations.reverse(pos.coords.latitude, pos.coords.longitude);
          choose(place);
          toast(t('planner.locationSet'), 'success');
        } catch {
          onChange({
            name: 'Current location',
            lat: pos.coords.latitude,
            lon: pos.coords.longitude,
          });
        } finally {
          setLoading(false);
        }
      },
      (err) => {
        setLoading(false);
        toast(err && err.code === 1 ? t('general.locationDenied') : t('general.locationError'), 'error');
      },
      { enableHighAccuracy: false, timeout: 8000 },
    );
  };

  const addFavourite = async (place, e) => {
    e.stopPropagation();
    try {
      await api.favourites.add({ name: place.name, lat: place.lat, lon: place.lon });
      toast(t('planner.favAdded'), 'success');
      const res = await api.favourites.list();
      setFavs(res.items || []);
    } catch (err) {
      toast(err.message || t('general.error'), 'error');
    }
  };

  const options = useMemo(() => {
    if (query.trim()) {
      return results.map((r) => ({ ...r, _kind: 'result' }));
    }
    return [
      ...favs.map((f) => ({ ...f, _kind: 'fav' })),
      ...recent
        .filter((r) => !favs.some((f) => f.name === r.name))
        .map((r) => ({ ...r, _kind: 'recent' })),
    ];
  }, [query, results, favs, recent]);

  const onKeyDown = (e) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setOpen(true);
      setActive((a) => (options.length ? (a + 1) % options.length : -1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActive((a) => (options.length ? (a - 1 + options.length) % options.length : -1));
    } else if (e.key === 'Enter') {
      if (open && options.length) {
        e.preventDefault();
        choose(options[active >= 0 ? active : 0]);
      }
    } else if (e.key === 'Escape') {
      setOpen(false);
    }
  };

  const Icon = icon === 'target' ? MapPinned : MapPin;
  const selected = Boolean(value && value.name === query);
  const hasQuery = query.trim().length > 0;

  return (
    <div className="loc-input" ref={wrapRef}>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <div className={`input-shell ${open ? 'focused' : ''} ${pickActive ? 'picking' : ''}`}>
        <Icon size={18} className="input-icon" aria-hidden="true" />
        <input
          id={id}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={active >= 0 && options[active] ? `${id}-opt-${active}` : undefined}
          autoComplete="off"
          value={query}
          onChange={handleInput}
          onFocus={() => setOpen(true)}
          onKeyDown={onKeyDown}
          placeholder={placeholder}
          className="loc-text"
        />
        {selected && (
          <button type="button" className="icon-btn small" onClick={() => { onChange(null); setQuery(''); setOpen(true); }} aria-label={t('general.clear')}>
            <X size={15} aria-hidden="true" />
          </button>
        )}
        <VoiceButton onTranscript={handleVoice} label={t('general.voiceInput')} />
        <button type="button" className="icon-btn" onClick={useCurrentLocation} aria-label={t('planner.useCurrentLocation')} title={t('planner.useCurrentLocation')}>
          <Crosshair size={17} aria-hidden="true" />
        </button>
        {onPickOnMap && (
          <button type="button" className={`icon-btn ${pickActive ? 'active' : ''}`} onClick={onPickOnMap} aria-label={t('planner.pickOnMap')} title={t('planner.pickOnMap')} aria-pressed={pickActive}>
            <MapPinned size={17} aria-hidden="true" />
          </button>
        )}
      </div>

      {open && (
        <div className="loc-dropdown" id={listId} role="listbox" aria-label={label}>
          {!hasQuery && options.length > 0 && (
            <div className="loc-section-label">{t('planner.recentFavourites')}</div>
          )}
          {hasQuery && loading && (
            <div className="loc-status" role="status">
              <span className="spinner small" aria-hidden="true" /> {t('general.loading')}
            </div>
          )}
          {hasQuery && !loading && error && <div className="loc-status error" role="alert">{error}</div>}
          {hasQuery && !loading && !error && options.length === 0 && (
            <div className="loc-status">{t('general.noResults')}</div>
          )}
          {options.map((opt, idx) => (
            <div
              key={`${opt.name}-${idx}`}
              id={`${id}-opt-${idx}`}
              role="option"
              aria-selected={idx === active}
              className={`loc-option ${idx === active ? 'active' : ''}`}
              onMouseEnter={() => setActive(idx)}
              onMouseDown={(e) => { e.preventDefault(); choose(opt); }}
            >
              <span className="loc-option-icon" aria-hidden="true">
                {opt._kind === 'fav' ? <Star size={15} /> : opt._kind === 'recent' ? <Search size={15} /> : <MapPin size={15} />}
              </span>
              <span className="loc-option-text">
                <span className="loc-option-name">{opt.name}</span>
                <span className="loc-option-sub">
                  {opt.district ? `${opt.district}${opt.city && opt.city !== opt.name ? ` · ${opt.city}` : ''}` : opt.display_name || ''}
                </span>
              </span>
              {user && opt._kind === 'result' && (
                <button
                  type="button"
                  className="icon-btn small"
                  onMouseDown={(e) => addFavourite(opt, e)}
                  aria-label={t('planner.favourite')}
                  title={t('planner.favourite')}
                >
                  <Star size={15} aria-hidden="true" />
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
