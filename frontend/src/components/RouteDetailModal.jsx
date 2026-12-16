import { useEffect, useState } from 'react';
import {
  Accessibility, ArrowRight, Clock, Footprints, Info, MapPin, Save, Share2, Square, Volume2, Check, Shuffle, TriangleAlert,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import Modal from './Modal';
import { AccessChip, ModeIcon } from './RouteCard';
import { useSettings } from '../context/SettingsContext';
import { useToast } from '../context/ToastContext';
import { formatClock, formatDateTime, formatDuration, routeSummaryText, MODE_KEYS } from '../utils';
import { isSpeechSynthesisSupported, speakText, stopSpeaking } from '../voice';

export default function RouteDetailModal({ open, onClose, route, saved, onSave, onShare, onCheckDisruptions }) {
  const { t, i18n } = useTranslation();
  const { settings } = useSettings();
  const { toast } = useToast();
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => {
    if (!open) {
      stopSpeaking();
      setSpeaking(false);
    }
    return () => stopSpeaking();
  }, [open]);

  if (!route) return null;
  const m = route.metrics;
  const acc = route.accessibility || {};

  const speakAll = () => {
    if (!isSpeechSynthesisSupported()) {
      toast(t('general.voiceUnsupported'), 'info');
      return;
    }
    if (speaking) {
      stopSpeaking();
      setSpeaking(false);
      return;
    }
    const ok = speakText(routeSummaryText(route), settings.language, { onEnd: () => setSpeaking(false) });
    if (ok) setSpeaking(true);
    else toast(t('general.voiceError'), 'error');
  };

  return (
    <Modal open={open} onClose={onClose} title={t('route.details')} wide>
      <div className="detail-summary">
        <div>
          <div className="detail-times">
            <span>{formatClock(m.depart)}</span>
            <ArrowRight size={16} aria-hidden="true" />
            <span>{formatClock(m.arrive)}</span>
          </div>
          <p className="muted small">
            {route.source?.name} → {route.destination?.name}
          </p>
        </div>
        <div className="badge-row">
          {(route.badges || []).map((b) => (
            <span key={b} className={`badge badge-${b}`}>{t(`route.${b === 'best_overall' ? 'bestOverall' : b === 'least_walking' ? 'leastWalking' : b === 'fewest_transfers' ? 'fewestTransfers' : b === 'most_accessible' ? 'mostAccessible' : b}`)}</span>
          ))}
        </div>
      </div>

      <dl className="metric-grid detail-metrics">
        <div><dt><Clock size={14} /> {t('route.duration')}</dt><dd>{formatDuration(m.duration_min)}</dd></div>
        <div><dt>₹ {t('route.fare')}</dt><dd>{m.fare === 0 ? t('route.free') : `₹${m.fare}`}</dd></div>
        <div><dt><Footprints size={14} /> {t('route.walking')}</dt><dd>{m.walking_m} m</dd></div>
        <div><dt><Clock size={14} /> {t('route.waiting')}</dt><dd>{m.waiting_min} min</dd></div>
        <div><dt><Shuffle size={14} /> {t('route.transfers')}</dt><dd>{m.transfers}</dd></div>
      </dl>

      <div className="detail-actions">
        <button type="button" className="btn btn-small btn-ghost" onClick={speakAll} aria-pressed={speaking}>
          {speaking ? <Square size={15} aria-hidden="true" /> : <Volume2 size={15} aria-hidden="true" />}
          {speaking ? t('route.stop') : t('route.speak')}
        </button>
        {onSave && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onSave(route)} disabled={saved}>
            {saved ? <Check size={15} /> : <Save size={15} />} {saved ? t('route.saved') : t('route.save')}
          </button>
        )}
        {onShare && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onShare(route)}>
            <Share2 size={15} /> {t('route.share')}
          </button>
        )}
        {onCheckDisruptions && (
          <button type="button" className="btn btn-small btn-ghost" onClick={() => onCheckDisruptions(route)}>
            <TriangleAlert size={15} /> {t('route.checkDisruptions')}
          </button>
        )}
      </div>

      <h3 className="section-h">{t('route.steps')}</h3>
      <ol className="leg-list">
        {(route.legs || []).map((leg, idx) => (
          <li key={idx} className={`leg-item leg-${leg.type}`}>
            <div className="leg-icon"><ModeIcon mode={leg.type === 'walk' ? 'walking' : leg.mode} size={17} /></div>
            <div className="leg-body">
              {leg.type === 'walk' ? (
                <>
                  <div className="leg-head">
                    <strong>{formatDuration(leg.duration_min)} · {leg.distance_m} m</strong>
                    <span className="muted small">{formatClock(leg.depart)} – {formatClock(leg.arrive)}</span>
                  </div>
                  <p>
                    {t('route.walkTo', { m: leg.distance_m, place: leg.to?.name })}
                    {' '}({leg.from?.name} → {leg.to?.name})
                  </p>
                </>
              ) : (
                <>
                  <div className="leg-head">
                    <strong>{leg.route_name}</strong>
                    <span className="muted small">{formatClock(leg.depart)} – {formatClock(leg.arrive)}</span>
                  </div>
                  <p className="small muted">
                    {leg.operator} · {t(`planner.${MODE_KEYS[leg.mode] || 'bus'}`)} · {t('route.towards', { stop: leg.headsign })}
                  </p>
                  <p>
                    <MapPin size={14} aria-hidden="true" /> {t('route.boardAt', { route: leg.route_name, stop: leg.from_stop.name })}
                    {' '}({formatClock(leg.depart)})
                  </p>
                  <p>
                    {t('route.rideTo', { stop: leg.to_stop.name })} · {formatClock(leg.arrive)}
                    {leg.wait_min > 0 ? ` · ${t('route.waitMinutes', { min: Math.round(leg.wait_min) })}` : ''}
                  </p>
                  {leg.via_stops?.length > 0 && (
                    <p className="small muted">{t('route.viaStops', { stops: leg.via_stops.join(', ') })}</p>
                  )}
                  <div className="chip-row">
                    <AccessChip accessibility={{ status: leg.accessibility }} />
                    <span className="chip subtle">₹{leg.fare}</span>
                    <span className="chip subtle">{leg.source_label}</span>
                  </div>
                </>
              )}
            </div>
          </li>
        ))}
      </ol>

      <div className="detail-cols">
        <div className="info-card">
          <h4><Accessibility size={16} aria-hidden="true" /> {t('route.accessibility')}</h4>
          <p><AccessChip accessibility={acc} /></p>
          <p className="small muted">{acc.note || t('route.accessNote')}</p>
          {acc.facilities?.length > 0 && (
            <p className="small">
              {t('route.facilities')}: {acc.facilities.map((f) => t(`route.facility_${f}`)).join(', ')}
            </p>
          )}
        </div>
        <div className="info-card">
          <h4><Info size={16} aria-hidden="true" /> {t('route.dataSource')}</h4>
          <p className="small">{route.data_source}</p>
          {route.last_updated && <p className="small muted">{t('route.lastUpdated')}: {formatDateTime(route.last_updated, i18n.language)}</p>}
          {route.estimate && (
            <p className="small muted">
              {t('route.estimate')}: {t('route.estimatedDelay', { min: route.estimate.delay_minutes })} · {t('route.predictedArrival')}{' '}
              {formatClock(route.estimate.predicted_arrival)} · {t('route.confidenceLow')}
            </p>
          )}
          <p className="small muted">{t('route.estimateNote')}</p>
        </div>
      </div>
    </Modal>
  );
}
