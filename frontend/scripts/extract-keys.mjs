// Extracts translation keys used in src/ and compares them with locales/en/translation.json
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const srcDir = path.join(root, 'src');

function walk(dir) {
  let out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name);
    if (entry.isDirectory()) out = out.concat(walk(p));
    else if (/\.(jsx?|mjs)$/.test(entry.name)) out.push(p);
  }
  return out;
}

function flatten(obj, prefix = '') {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) Object.assign(out, flatten(v, key));
    else out[key] = v;
  }
  return out;
}

const en = JSON.parse(fs.readFileSync(path.join(srcDir, 'locales/en/translation.json'), 'utf8'));
const enFlat = flatten(en);

const used = new Set();
const re = /\bt\(\s*['"]([a-zA-Z0-9_.-]+)['"]/g;
for (const file of walk(srcDir)) {
  const text = fs.readFileSync(file, 'utf8');
  let m;
  while ((m = re.exec(text))) used.add(m[1]);
  // dynamic keys
  const dyn = [
    [/\bt\(`community\.cat_\$\{/g, ['broken_lift', 'broken_ramp', 'blocked_footpath', 'inaccessible_bus_stop', 'inaccessible_station', 'stairs', 'crowding', 'delays', 'obstacles', 'other'].map((c) => `community.cat_${c}`)],
    [/\bt\(`community\.status_\$\{/g, ['pending', 'under_review', 'verified', 'resolved', 'rejected'].map((s) => `community.status_${s}`)],
    [/\bt\(`planner\.\$\{MODE_KEYS/g, ['planner.bus', 'planner.cityBus', 'planner.metro', 'planner.train', 'planner.walking']],
    [/\bt\(`route\.\$\{key\}`/g, ['route.verified', 'route.inaccessible', 'route.userReported', 'route.unknown']],
    [/\bt\(`route\.\$\{accessKey\}`/g, ['route.verified', 'route.inaccessible', 'route.userReported', 'route.unknown']],
    [/\bt\(`route\.\$\{BADGE_KEYS/g, []],
    [/\bt\(`route\.facility_\$\{f\}/g, ['route.facility_lift', 'route.facility_ramp', 'route.facility_accessible_toilet', 'route.facility_tactile_paving']],
    [/\bt\(`profile\.\$\{/g, ['profile.account', 'profile.preferences', 'profile.saved', 'profile.recent', 'profile.notifications']],
    [/\bt\(`a11y\./g, []],
  ];
  for (const [regex, keys] of dyn) {
    if (regex.test(text)) keys.forEach((k) => used.add(k));
  }
}

// badge keys built dynamically
Object.values({ best_overall: 'bestOverall', fastest: 'fastest', cheapest: 'cheapest', least_walking: 'leastWalking', fewest_transfers: 'fewestTransfers', most_accessible: 'mostAccessible' })
  .forEach((k) => used.add(`route.${k}`));
['route.whyBestOverall', 'route.whyFastest', 'route.whyCheapest', 'route.whyLeastWalking', 'route.whyFewestTransfers', 'route.whyMostAccessible'].forEach((k) => used.add(k));
['planner.pickSourceHint', 'planner.pickDestHint'].forEach((k) => used.add(k));
['community.status_pending', 'community.status_under_review', 'community.status_verified', 'community.status_resolved', 'community.status_rejected'].forEach((k) => used.add(k));
['planner.source', 'planner.destination', 'planner.mapPickActive', 'planner.myLocation', 'planner.layerRoutes', 'planner.layerStops', 'planner.layerAlerts', 'planner.layerReports', 'planner.fitRoute'].forEach((k) => used.add(k));
['auth.demoUser', 'auth.demoAdmin'].forEach((k) => used.add(k));
['nav.notifications', 'notifications.title', 'profile.notifications'].forEach((k) => used.add(k));
['route.optionN'].forEach((k) => used.add(k));

const missingInEn = [...used].filter((k) => !(k in enFlat)).sort();
const unusedInEn = Object.keys(enFlat).filter((k) => !used.has(k)).sort();
console.log('USED:', used.size, 'EN KEYS:', Object.keys(enFlat).length);
console.log('\nMISSING IN EN (' + missingInEn.length + '):');
missingInEn.forEach((k) => console.log('  ' + k));
console.log('\nUNUSED IN EN (' + unusedInEn.length + '):');
unusedInEn.forEach((k) => console.log('  ' + k));
