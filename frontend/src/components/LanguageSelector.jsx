import { Globe2 } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { LANGUAGES } from '../i18n';
import { useSettings } from '../context/SettingsContext';
import coverage from '../locales/coverage.json';

export function coveragePercent(code) {
  const total = coverage.total || 1;
  const done = coverage.translated?.[code] ?? 0;
  return Math.round((done / total) * 100);
}

export default function LanguageSelector({ compact = false }) {
  const { t } = useTranslation();
  const { settings, updateSettings } = useSettings();
  const pct = coveragePercent(settings.language);
  return (
    <label className={`lang-select ${compact ? 'lang-compact' : ''}`}>
      <Globe2 size={16} aria-hidden="true" />
      <span className="sr-only">{t('nav.language')}</span>
      <select
        aria-label={t('nav.language')}
        value={settings.language}
        onChange={(e) => updateSettings({ language: e.target.value })}
      >
        {LANGUAGES.map((l) => (
          <option key={l.code} value={l.code} lang={l.code}>
            {l.native}{coveragePercent(l.code) < 100 ? ` (${coveragePercent(l.code)}%)` : ''}
          </option>
        ))}
      </select>
      {pct < 100 && <span className="sr-only">{t('a11y.fallbackNote')}</span>}
    </label>
  );
}
