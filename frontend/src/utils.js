export function formatClock(iso) {
  if (!iso) return '--:--';
  const m = String(iso).match(/T(\d{2}:\d{2})/);
  return m ? m[1] : String(iso).slice(0, 5);
}

export function formatDuration(minutes) {
  const m = Math.max(0, Math.round(Number(minutes) || 0));
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60);
  const rem = m % 60;
  return rem ? `${h} h ${String(rem).padStart(2, '0')} min` : `${h} h`;
}

export function formatDateTime(iso, language = 'en') {
  if (!iso) return '—';
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return new Intl.DateTimeFormat(language, { dateStyle: 'medium', timeStyle: 'short' }).format(d);
  } catch {
    return String(iso);
  }
}

export function formatDateShort(iso, language = 'en') {
  if (!iso) return '—';
  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);
    return new Intl.DateTimeFormat(language, { dateStyle: 'medium' }).format(d);
  } catch {
    return String(iso);
  }
}

export function formatDay(d, language = 'en') {
  try {
    return new Intl.DateTimeFormat(language, { weekday: 'short', day: 'numeric', month: 'short' }).format(d);
  } catch {
    return d.toDateString();
  }
}

export function todayInputValue(date = new Date()) {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function defaultDepartureTime() {
  const d = new Date();
  d.setMinutes(d.getMinutes() + 20);
  d.setMinutes(d.getMinutes() - (d.getMinutes() % 5), 0, 0);
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

export const MODE_KEYS = { bus: 'bus', city_bus: 'cityBus', metro: 'metro', train: 'train', walking: 'walking' };

export const BADGE_KEYS = {
  best_overall: 'bestOverall',
  fastest: 'fastest',
  cheapest: 'cheapest',
  least_walking: 'leastWalking',
  fewest_transfers: 'fewestTransfers',
  most_accessible: 'mostAccessible',
};

export const ACCESS_STATUS_KEY = {
  verified_accessible: 'verified',
  verified_inaccessible: 'inaccessible',
  user_reported: 'userReported',
  unknown: 'unknown',
};

export function routeSummaryText(route) {
  return (route.steps || []).map((s) => s.text).join(' ');
}

export function encodePlace(place) {
  return encodeURIComponent(`${place.name}|${place.lat}|${place.lon}`);
}

export function decodePlace(raw) {
  if (!raw) return null;
  try {
    const [name, lat, lon] = decodeURIComponent(raw).split('|');
    const la = Number(lat);
    const lo = Number(lon);
    if (!name || Number.isNaN(la) || Number.isNaN(lo)) return null;
    return { name, lat: la, lon: lo };
  } catch {
    return null;
  }
}

export function shareUrlFor(source, destination, departAt) {
  const qs = new URLSearchParams();
  qs.set('s', `${source.name}|${source.lat}|${source.lon}`);
  qs.set('d', `${destination.name}|${destination.lat}|${destination.lon}`);
  if (departAt) qs.set('t', departAt);
  qs.set('go', '1');
  return `${window.location.origin}/?${qs.toString()}`;
}

export function socketDistanceKm(a, b) {
  const R = 6371;
  const toRad = (x) => (x * Math.PI) / 180;
  const dLat = toRad(b.lat - a.lat);
  const dLon = toRad(b.lon - a.lon);
  const lat1 = toRad(a.lat);
  const lat2 = toRad(b.lat);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
