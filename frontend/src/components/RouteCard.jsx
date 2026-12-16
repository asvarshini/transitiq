import { memo } from 'react';
import {
  Accessibility, ArrowRight, Bus, Check, Clock, Footprints, IndianRupee, Info, Map as MapIcon,
  Save, Share2, Shuffle, TramFront, TrainFront, TriangleAlert,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { formatClock, formatDateTime, formatDuration, BADGE_KEYS, ACCESS_STATUS_KEY, MODE_KEYS } from '../utils';

export function ModeIcon({ mode, size = 15 }) {
  if (mode === 'metro') return <TramFront size={size} aria-hidden="true" />;
  if (mode === 'train') return <TrainFront size={size} aria-hidden="true" />;
  if (mode === 'bus' || mode === 'city_bus') return <Bus size={size} aria-hidden="true" />;
  return <Footprints size={size} aria-hidden="true" />;
}

export function AccessChip({ accessibility }) {
  const { t } = useTranslation();
  const status = accessibility?.status || 'unknown';
  const key = ACCESS_STATUS_KEY[status] || 'unknown';
  const cls = status === 'verified_accessible' ? 'ok' : status === 'verified_inaccessible' ? 'bad' : 'warn';
  return (
    <span className={`chip access-chip ${cls}`}>
      <Accessibility size={14} aria-hidden="true" /> {t(`route.${key}`)}
    </span>
  );
}

function RouteCard({
  route,
  selected = false,
  onSelect,
  onDetails,
  onSave,
  onShare,
  saved = false,
  compareEnabled = true,
  compareChecked = false,
  onCompareToggle,
  onCheckDisruptions,
  compact = false,
}) {
  const { t, i18n } = useTranslation();
  const m = route.metrics;
  const rideLegs = (route.legs || []).filter((l) => l.type === 'ride');
  const walkLegs = (route.legs || []).filter((l) => l.type === 'walk');
  const accessStatus = route.accessibility?.status || 'unknown';

  const whyLine = (code) => {
    if (code.code === 'best_overall') return t('route.whyBestOverall');
    if (code.code === 'fastest') return t('route.whyFastest', { value: code.value });
    if (code.code === 'cheapest') return t('route.whyCheapest', { value: code.value });
    if (code.code === 'least_walking') return t('route.whyLeastWalking', { value: code.value });
    if (code.code === 'fewest_transfers') return t('route.whyFewestTransfers', { value: code.value });
    if (code.code === 'most_accessible') return t('route.whyMostAccessible');
    return '';
  };

  return (
    <article
      id={`route-card-${route.id}`}
      className={`route-card ${selected ? 'selected' : ''} ${compact ? 'compact' : ''}`}
      aria-label={`${t('route.optionN', { n: route.optionIndex || 1 })}: ${formatDuration(m.duration_min)}`}
    >
      <div className="route-card-top">
        <div className="badge-row">
          {(route.badges || []).map((b) => (
            <span key={b} className={`badge badge-${b}`}>
              {t(`route.${BADGE_KEYS[b] || 'bestOverall'}`)}
            </span>
          ))}
        </div>
        {!compact && (
          <div className="route-times">
            <span className="time-strong">{formatClock(m.depart)}</span>
            <ArrowRight size={14} aria-hidden="true" />
            <span className="time-strong">{formatClock(m.arrive)}</span>
          </div>
        )}
      </div>

      {compact && (
        <div className="route-times">
          <span className="time-strong">{formatClock(m.depart)}</span>
          <ArrowRight size={14} aria-hidden="true" />
          <span className="time-strong">{formatClock(m.arrive)}</span>
        </div>
      )}

      <div className="leg-strip" aria-hidden="true">
        {(route.legs || []).map((leg, idx) =>
          leg.type === 'walk' ? (
            <span key={idx} className="leg-pill walk">
              <Footprints size={13} /> {leg.distance_m} m
            </span>
          ) : (
            <span key={idx} className={`leg-pill mode-${leg.mode}`} title={leg.route_name}>
              <ModeIcon mode={leg.mode} size={13} /> {t(`planner.${MODE_KEYS[leg.mode] || 'bus'}`)}
            </span>
          ),
        )}
      </div>

      <dl className="metric-grid">
        <div>
          <dt><Clock size={14} aria-hidden="true" /> {t('route.duration')}</dt>
          <dd>{formatDuration(m.duration_min)}</dd>
        </div>
        <div>
          <dt><IndianRupee size={14} aria-hidden="true" /> {t('route.fare')}</dt>
          <dd>{m.fare === 0 ? t('route.free') : `₹${m.fare}`}</dd>
        </div>
        <div>
          <dt><Footprints size={14} aria-hidden="true" /> {t('route.walking')}</dt>
          <dd>{m.walking_m} m</dd>
        </div>
        <div>
          <dt><Clock size={14} aria-hidden="true" /> {t('route.waiting')}</dt>
          <dd>{m.waiting_min} min</dd>
        </div>
        <div>
          <dt><Shuffle size={14} aria-hidden="true" /> {t('route.transfers')}</dt>
          <dd>{m.transfers}</dd>
        </div>
      </dl>

      <div className="route-stops">
        {rideLegs.length === 0
          ? t('route.noLegs')
          : rideLegs.map((leg, idx) => (
              <div key={idx} className="route-stop-line">
                <ModeIcon mode={leg.mode} size={14} />
                <span className="route-stop-text">
                  {leg.from_stop.name} <ArrowRight size={12} aria-hidden="true" /> {leg.to_stop.name}
                </span>
                {!compact && <span className="route-stop-route">{leg.route_name}</span>}
              </div>
            ))}
      </div>

      <div className="chip-row">
        <AccessChip accessibility={route.accessibility} />
        {walkLegs.length > 0 && (
          <span className="chip subtle">
            <Footprints size={13} aria-hidden="true" /> {formatDuration(m.walking_min)}
          </span>
        )}
        {accessStatus === 'unknown' || accessStatus === 'user_reported' ? (
          <span className="chip subtle warn">
            <TriangleAlert size={13} aria-hidden="true" /> {t('route.accessUnknownShort')}
          </span>
        ) : null}
      </div>

      {!compact && (route.why || []).length > 0 && (
        <p className="why-line">
          <Info size={14} aria-hidden="true" /> {t('route.why')}: {whyLine(route.why_codes?.[0] || {})}
        </p>
      )}

      {!compact && (
        <div className="route-meta">
          <span>{t('route.dataSource')}: {route.data_source}</span>
          {route.last_updated && <span>{t('route.lastUpdated')}: {formatDateTime(route.last_updated, i18n.language)}</span>}
          {route.estimate && (
            <span>
              {t('route.estimate')}: {t('route.estimatedDelay', { min: route.estimate.delay_minutes })} · {t('route.predictedArrival')}{' '}
              {formatClock(route.estimate.predicted_arrival)}
            </span>
          )}
        </div>
      )}

      <div className="route-actions">
        {onSelect && (
          <button type="button" className={`btn btn-small ${selected ? 'btn-primary' : 'btn-ghost'}`} onClick={() => onSelect(route)} aria-pressed={selected}>
            <MapIcon size={15} aria-hidden="true" /> {selected ? t('route.onMap') : t('route.showOnMap')}
          </button>
        )}
        {onDetails && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onDetails(route)}>
            <Info size={15} aria-hidden="true" /> {t('route.details')}
          </button>
        )}
        {onCompareToggle && compareEnabled && (
          <label className="compare-check">
            <input type="checkbox" checked={compareChecked} onChange={() => onCompareToggle(route)} />
            {t('route.compare')}
          </label>
        )}
        {onSave && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onSave(route)} disabled={saved}>
            {saved ? <Check size={15} aria-hidden="true" /> : <Save size={15} aria-hidden="true" />}
            {saved ? t('route.saved') : t('route.save')}
          </button>
        )}
        {onShare && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onShare(route)}>
            <Share2 size={15} aria-hidden="true" /> {t('route.share')}
          </button>
        )}
        {onCheckDisruptions && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onCheckDisruptions(route)}>
            <TriangleAlert size={15} aria-hidden="true" /> {t('route.checkDisruptions')}
          </button>
        )}
      </div>
    </article>
  );
}

export default memo(RouteCard);
