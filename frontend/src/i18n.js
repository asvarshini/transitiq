import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

import en from './locales/en/translation.json';
import kn from './locales/kn/translation.json';
import hi from './locales/hi/translation.json';
import ta from './locales/ta/translation.json';
import te from './locales/te/translation.json';
import ml from './locales/ml/translation.json';
import mr from './locales/mr/translation.json';
import bn from './locales/bn/translation.json';
import ur from './locales/ur/translation.json';
import gu from './locales/gu/translation.json';
import pa from './locales/pa/translation.json';
import or from './locales/or/translation.json';
import as from './locales/as/translation.json';

export const LANGUAGES = [
  { code: 'en', native: 'English', speech: 'en-IN' },
  { code: 'kn', native: 'ಕನ್ನಡ', speech: 'kn-IN' },
  { code: 'hi', native: 'हिन्दी', speech: 'hi-IN' },
  { code: 'ta', native: 'தமிழ்', speech: 'ta-IN' },
  { code: 'te', native: 'తెలుగు', speech: 'te-IN' },
  { code: 'ml', native: 'മലയാളം', speech: 'ml-IN' },
  { code: 'mr', native: 'मराठी', speech: 'mr-IN' },
  { code: 'bn', native: 'বাংলা', speech: 'bn-IN' },
  { code: 'ur', native: 'اردو', speech: 'ur-IN' },
  { code: 'gu', native: 'ગુજરાતી', speech: 'gu-IN' },
  { code: 'pa', native: 'ਪੰਜਾਬੀ', speech: 'pa-IN' },
  { code: 'or', native: 'ଓଡ଼ିଆ', speech: 'or-IN' },
  { code: 'as', native: 'অসমীয়া', speech: 'as-IN' },
];

export const RTL_LANGS = ['ur', 'ar', 'he', 'fa'];

export const resources = {
  en: { translation: en },
  kn: { translation: kn },
  hi: { translation: hi },
  ta: { translation: ta },
  te: { translation: te },
  ml: { translation: ml },
  mr: { translation: mr },
  bn: { translation: bn },
  ur: { translation: ur },
  gu: { translation: gu },
  pa: { translation: pa },
  or: { translation: or },
  as: { translation: as },
};

const saved = (() => {
  try {
    const raw = localStorage.getItem('transitiq.settings');
    return raw ? JSON.parse(raw).language : null;
  } catch {
    return null;
  }
})();

i18n.use(initReactI18next).init({
  resources,
  lng: LANGUAGES.some((l) => l.code === saved) ? saved : 'en',
  fallbackLng: 'en',
  supportedLngs: LANGUAGES.map((l) => l.code),
  interpolation: { escapeValue: false },
  returnEmptyString: false,
});

function applyDocumentLanguage(lng) {
  const lang = LANGUAGES.find((l) => l.code === lng) || LANGUAGES[0];
  document.documentElement.lang = lang.code;
  document.documentElement.dir = RTL_LANGS.includes(lang.code) ? 'rtl' : 'ltr';
}

applyDocumentLanguage(i18n.language);
i18n.on('languageChanged', applyDocumentLanguage);

export function speechLangFor(code) {
  const lang = LANGUAGES.find((l) => l.code === code) || LANGUAGES[0];
  return lang.speech;
}

export default i18n;
