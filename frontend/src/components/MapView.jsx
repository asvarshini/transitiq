import { useEffect, useMemo, useState } from 'react';
import { MapContainer, Marker, Polyline, Popup, TileLayer, useMap, useMapEvents } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { useTranslation } from 'react-i18next';
import { LocateFixed, Maximize2 } from 'lucide-react';

const markerIcons = {};
function markerIcon(kind) {
  if (!markerIcons[kind]) {
    markerIcons[kind] = L.divIcon({
      className: `map-marker map-marker-${kind}`,
      html: '<span></span>',
      iconSize: kind === 'source' || kind === 'dest' ? [22, 22] : [14, 14],
      iconAnchor: kind === 'source' || kind === 'dest' ? [11, 11] : [7, 7],
      popupAnchor: [0, -10],
    });
  }
  return markerIcons[kind];
}

const ACCESS_KEY = {
  verified_accessible: 'route.verified',
  verified_inaccessible: 'route.inaccessible',
  user_reported: 'route.userReported',
  unknown: 'route.unknown',
};

const ROUTE_COLORS = ['#0ea5e9', '#14b8a6', '#6366f1', '#f59e0b', '#ec4899', '#22c55e'];

function MapController({ bounds, fitKey }) {
  const map = useMap();
  useEffect(() => {
    if (!bounds || !bounds.isValid()) return;
    try {
      map.fitBounds(bounds, { padding: [34, 34], maxZoom: 14 });
    } catch {
      /* ignore */
    }
  }, [fitKey, map, bounds]);
  return null;
}

function MapClickCatcher({ pickMode, onMapPick }) {
  useMapEvents({
    click(e) {
      if (pickMode && onMapPick) onMapPick(e.latlng.lat, e.latlng.lng);
    },
  });
  return null;
}

export default function MapView({
  routes = [],
  selectedRouteId = null,
  onSelectRoute,
  onHighlightStop,
  source,
  destination,
  alerts = [],
  reports = [],
  currentLocation = null,
  pickMode = false,
  onMapPick,
  height = 460,
  fitKeyExtra = '',
}) {
  const { t } = useTranslation();
  const [layers, setLayers] = useState({ routes: true, stops: true, alerts: true, reports: true });
  const [tileError, setTileError] = useState(false);
  const [fitTick, setFitTick] = useState(0);

  const visibleRoutes = routes.filter((r) => !r._hidden);

  const stopMap = useMemo(() => {
    const map = new Map();
    visibleRoutes.forEach((route) => {
      (route.legs || []).forEach((leg) => {
        if (leg.type !== 'ride') return;
        [leg.from_stop, leg.to_stop].forEach((s) => {
          if (s && s.id && !map.has(s.id)) map.set(s.id, s);
        });
      });
    });
    return map;
  }, [visibleRoutes]);

  const bounds = useMemo(() => {
    const pts = [];
    visibleRoutes.forEach((route) => {
      (route.legs || []).forEach((leg) => {
        (leg.path || []).forEach((p) => pts.push(p));
      });
    });
    if (source) pts.push([source.lat, source.lon]);
    if (destination) pts.push([destination.lat, destination.lon]);
    if (!pts.length) return null;
    return L.latLngBounds(pts);
  }, [visibleRoutes, source, destination]);

  const fitKey = `${selectedRouteId || 'all'}|${visibleRoutes.length}|${fitTick}|${fitKeyExtra}`;

  const center = useMemo(() => {
    if (source) return [source.lat, source.lon];
    return [13.0, 76.6];
  }, [source]);

  const toggleLayer = (key) => setLayers((prev) => ({ ...prev, [key]: !prev[key] }));

  const selectedIndex = visibleRoutes.findIndex((r) => r.id === selectedRouteId);

  return (
    <div className="map-wrap" style={{ height }}>
      <MapContainer center={center} zoom={7} scrollWheelZoom className="map-canvas" attributionControl>
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          eventHandlers={{
            tileerror: () => setTileError(true),
          }}
        />
        <MapController bounds={bounds} fitKey={fitKey} />
        <MapClickCatcher pickMode={pickMode} onMapPick={onMapPick} />

        {layers.routes &&
          visibleRoutes.map((route, idx) => {
            const isSelected = route.id === selectedRouteId;
            const hasSelection = Boolean(selectedRouteId);
            const color = ROUTE_COLORS[idx % ROUTE_COLORS.length];
            const opacity = !hasSelection ? 0.85 : isSelected ? 1 : 0.28;
            const weight = isSelected ? 6 : 4;
            return (route.legs || []).map((leg, legIdx) => {
              if (!leg.path || leg.path.length < 2) return null;
              const walk = leg.type === 'walk';
              return (
                <Polyline
                  key={`${route.id}-${legIdx}`}
                  positions={leg.path}
                  pathOptions={{
                    color: walk ? '#64748b' : color,
                    weight: walk ? Math.max(2, weight - 2) : weight,
                    opacity,
                    dashArray: walk ? '4 8' : null,
                    lineCap: 'round',
                  }}
                  eventHandlers={{
                    click: () => {
                      if (onSelectRoute) onSelectRoute(route.id);
                    },
                  }}
                />
              );
            });
          })}

        {layers.stops &&
          Array.from(stopMap.values()).map((s) => (
            <Marker
              key={s.id}
              position={[s.lat, s.lon]}
              icon={markerIcon('stop')}
              eventHandlers={{
                click: () => {
                  if (onHighlightStop) onHighlightStop(s);
                },
              }}
            >
              <Popup>
                <strong>{s.name}</strong>
                <br />
                {s.district}
                <br />
                <span className="popup-muted">{t(ACCESS_KEY[s.accessibility] || 'route.unknown')}</span>
              </Popup>
            </Marker>
          ))}

        {layers.alerts &&
          alerts
            .filter((a) => a.stop_lat != null && a.stop_lon != null)
            .map((a) => (
              <Marker key={`alert-${a.id}`} position={[a.stop_lat, a.stop_lon]} icon={markerIcon('alert')}>
                <Popup>
                  <strong>{a.title}</strong>
                  <br />
                  {a.description}
                  <br />
                  <span className="popup-muted">{a.source_label}</span>
                </Popup>
              </Marker>
            ))}

        {layers.reports &&
          reports
            .filter((r) => r.lat != null && r.lon != null)
            .map((r) => (
              <Marker key={`report-${r.id}`} position={[r.lat, r.lon]} icon={markerIcon('report')}>
                <Popup>
                  <strong>{r.location_name}</strong>
                  <br />
                  {t(`community.cat_${r.category}`)}
                  <br />
                  {r.verification_label}
                </Popup>
              </Marker>
            ))}

        {source && (
          <Marker position={[source.lat, source.lon]} icon={markerIcon('source')}>
            <Popup>
              <strong>{t('planner.source')}:</strong> {source.name}
            </Popup>
          </Marker>
        )}
        {destination && (
          <Marker position={[destination.lat, destination.lon]} icon={markerIcon('dest')}>
            <Popup>
              <strong>{t('planner.destination')}:</strong> {destination.name}
            </Popup>
          </Marker>
        )}
        {currentLocation && (
          <Marker position={[currentLocation.lat, currentLocation.lon]} icon={markerIcon('me')}>
            <Popup>{t('planner.myLocation')}</Popup>
          </Marker>
        )}
      </MapContainer>

      {pickMode && (
        <div className="map-banner" role="status">
          {t('planner.mapPickActive')}
        </div>
      )}
      {tileError && (
        <div className="map-banner warn" role="status">
          {t('general.mapError')}
        </div>
      )}

      <div className="map-controls" role="group" aria-label={t('planner.mapLayers')}>
        <div className="map-layers">
          {[
            ['routes', t('planner.layerRoutes')],
            ['stops', t('planner.layerStops')],
            ['alerts', t('planner.layerAlerts')],
            ['reports', t('planner.layerReports')],
          ].map(([key, label]) => (
            <label key={key} className="map-layer-check">
              <input type="checkbox" checked={layers[key]} onChange={() => toggleLayer(key)} />
              {label}
            </label>
          ))}
        </div>
        <div className="map-buttons">
          <button type="button" className="icon-btn map-btn" onClick={() => setFitTick((v) => v + 1)} aria-label={t('planner.fitRoute')} title={t('planner.fitRoute')}>
            <Maximize2 size={16} aria-hidden="true" />
          </button>
          {onMapPick && (
            <button type="button" className={`icon-btn map-btn ${pickMode ? 'active' : ''}`} onClick={() => onMapPick(null)} aria-label={t('planner.pickOnMap')} title={t('planner.pickOnMap')}>
              <LocateFixed size={16} aria-hidden="true" />
            </button>
          )}
        </div>
      </div>
      {visibleRoutes.length > 1 && (
        <div className="map-legend" aria-hidden="true">
          {visibleRoutes.map((r, idx) => (
            <span key={r.id} className={`legend-item ${r.id === selectedRouteId ? 'selected' : ''}`}>
              <i style={{ background: ROUTE_COLORS[idx % ROUTE_COLORS.length] }} />
              {t('route.optionN', { n: idx + 1 })}
              {idx === selectedIndex ? '' : ''}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
