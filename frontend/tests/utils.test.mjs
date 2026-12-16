import test from 'node:test';
import assert from 'node:assert/strict';
import {
  formatClock,
  formatDuration,
  encodePlace,
  decodePlace,
  socketDistanceKm,
  MODE_KEYS,
  BADGE_KEYS,
  ACCESS_STATUS_KEY,
} from '../src/utils.js';

test('formatClock extracts HH:MM', () => {
  assert.equal(formatClock('2026-01-01T09:05:00'), '09:05');
  assert.equal(formatClock(null), '--:--');
});

test('formatDuration formats minutes and hours', () => {
  assert.equal(formatDuration(45), '45 min');
  assert.equal(formatDuration(60), '1 h');
  assert.equal(formatDuration(125), '2 h 05 min');
  assert.equal(formatDuration(-5), '0 min');
});

test('encodePlace and decodePlace round trip', () => {
  const place = { name: 'Mysuru Palace', lat: 12.3052, lon: 76.6553 };
  assert.deepEqual(decodePlace(encodePlace(place)), place);
});

test('decodePlace rejects invalid values', () => {
  assert.equal(decodePlace('only-a-name'), null);
  assert.equal(decodePlace(''), null);
  assert.equal(decodePlace('Place|abc|77.5'), null);
});

test('socketDistanceKm is plausible for Bengaluru to Mysuru', () => {
  const km = socketDistanceKm({ lat: 12.9767, lon: 77.5713 }, { lat: 12.2958, lon: 76.6394 });
  assert.ok(km > 120 && km < 150, `unexpected distance ${km}`);
});

test('translation key maps cover all modes and badges', () => {
  assert.deepEqual(Object.keys(MODE_KEYS).sort(), ['bus', 'city_bus', 'metro', 'train', 'walking']);
  assert.equal(Object.keys(BADGE_KEYS).length, 6);
  assert.equal(Object.keys(ACCESS_STATUS_KEY).length, 4);
});
