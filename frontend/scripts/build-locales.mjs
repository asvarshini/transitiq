// Builds src/locales/<code>/translation.json from English + per-language overrides in locales-src/.
// Any key not translated falls back to English and is reported in the coverage summary.
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const enFile = path.join(root, 'src/locales/en/translation.json');
const en = JSON.parse(fs.readFileSync(enFile, 'utf8'));
const srcDir = path.join(root, 'locales-src');
const outRoot = path.join(root, 'src/locales');

const isObj = (v) => v && typeof v === 'object' && !Array.isArray(v);

function merge(base, override, trail = '') {
  const out = { ...base };
  for (const [k, v] of Object.entries(override || {})) {
    if (isObj(v)) {
      out[k] = merge(isObj(out[k]) ? out[k] : {}, v, `${trail}${k}.`);
    } else if (typeof v === 'string' && v.trim()) {
      out[k] = v;
    }
  }
  return out;
}

function countLeaves(obj) {
  return Object.values(obj).reduce((n, v) => n + (isObj(v) ? countLeaves(v) : 1), 0);
}

function collectUnknown(enObj, override, trail = '') {
  const unknown = [];
  for (const [k, v] of Object.entries(override || {})) {
    if (!(k in enObj)) unknown.push(trail + k);
    else if (isObj(v)) unknown.push(...collectUnknown(enObj[k] || {}, v, `${trail}${k}.`));
  }
  return unknown;
}

const total = countLeaves(en);
const coverage = {};
const codes = fs.readdirSync(srcDir).filter((f) => f.endsWith('.json')).map((f) => f.replace('.json', ''));
if (!codes.includes('en')) {
  codes.push('en');
}
for (const code of codes) {
  if (code === 'en') continue;
  const override = JSON.parse(fs.readFileSync(path.join(srcDir, `${code}.json`), 'utf8'));
  const merged = merge(en, override);
  const unknown = collectUnknown(en, override);
  const dir = path.join(outRoot, code);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'translation.json'), JSON.stringify(merged, null, 2) + '\n');
  const leaves = countLeaves(override);
  coverage[code] = leaves;
  const cov = ((leaves / total) * 100).toFixed(1);
  console.log(`${code}: ${leaves}/${total} keys translated (${cov}%)${unknown.length ? ` — UNKNOWN KEYS: ${unknown.join(', ')}` : ''}`);
}
coverage.en = total;
fs.writeFileSync(path.join(outRoot, 'coverage.json'), JSON.stringify({ total, translated: coverage }, null, 2) + '\n');
