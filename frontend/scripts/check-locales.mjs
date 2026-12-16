// Fails if any locale is missing a key from English, has an empty value, or is not registered in i18n.js
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const en = JSON.parse(fs.readFileSync(path.join(root, 'src/locales/en/translation.json'), 'utf8'));
const i18nSrc = fs.readFileSync(path.join(root, 'src/i18n.js'), 'utf8');

function flatten(obj, prefix = '') {
  const out = {};
  for (const [k, v] of Object.entries(obj)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === 'object' && !Array.isArray(v)) Object.assign(out, flatten(v, key));
    else out[key] = v;
  }
  return out;
}

const enFlat = flatten(en);
const codes = fs.readdirSync(path.join(root, 'src/locales')).filter((d) => fs.statSync(path.join(root, 'src/locales', d)).isDirectory());
let failed = false;
for (const code of codes) {
  const loc = JSON.parse(fs.readFileSync(path.join(root, 'src/locales', code, 'translation.json'), 'utf8'));
  const flat = flatten(loc);
  const missing = Object.keys(enFlat).filter((k) => !(k in flat));
  const empty = Object.keys(flat).filter((k) => typeof flat[k] !== 'string' || !flat[k].trim());
  if (missing.length || empty.length) {
    failed = true;
    console.log(`${code}: missing ${missing.length} [${missing.slice(0, 8).join(', ')}] empty ${empty.length}`);
  } else {
    console.log(`${code}: OK (${Object.keys(flat).length} keys)`);
  }
}
for (const code of ['en', 'kn', 'hi', 'ta', 'te', 'ml', 'mr', 'bn', 'ur', 'gu', 'pa', 'or', 'as']) {
  if (!i18nSrc.includes(`from './locales/${code}/translation.json'`)) {
    failed = true;
    console.log(`i18n.js does not import locale ${code}`);
  }
}
console.log(`locales: ${codes.length}`);
process.exit(failed ? 1 : 0);
