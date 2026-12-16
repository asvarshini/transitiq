import { Moon, Sun, Contrast, Accessibility, Volume2, MonitorSmartphone } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import Modal from './Modal';
import { useSettings } from '../context/SettingsContext';
import LanguageSelector from './LanguageSelector';

function Toggle({ id, label, checked, onChange, hint }) {
  return (
    <label className="toggle-row" htmlFor={id}>
      <span className="toggle-text">
        <span className="toggle-label">{label}</span>
        {hint && <span className="toggle-hint">{hint}</span>}
      </span>
      <span className="switch">
        <input id={id} type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
        <span className="switch-track" aria-hidden="true" />
      </span>
    </label>
  );
}

export default function AccessibilityPanel({ open, onClose }) {
  const { t } = useTranslation();
  const { settings, updateSettings } = useSettings();

  return (
    <Modal open={open} onClose={onClose} title={t('a11y.title')}>
      <p className="muted small">{t('a11y.note')}</p>

      <div className="setting-block">
        <h3>{t('a11y.theme')}</h3>
        <div className="segmented" role="group" aria-label={t('a11y.theme')}>
          <button
            type="button"
            className={settings.theme === 'light' ? 'active' : ''}
            aria-pressed={settings.theme === 'light'}
            onClick={() => updateSettings({ theme: 'light' })}
          >
            <Sun size={16} aria-hidden="true" /> {t('a11y.light')}
          </button>
          <button
            type="button"
            className={settings.theme === 'dark' ? 'active' : ''}
            aria-pressed={settings.theme === 'dark'}
            onClick={() => updateSettings({ theme: 'dark' })}
          >
            <Moon size={16} aria-hidden="true" /> {t('a11y.dark')}
          </button>
        </div>
      </div>

      <div className="setting-block">
        <h3>{t('nav.language')}</h3>
        <div className="row gap">
          <LanguageSelector />
        </div>
        <p className="muted small">{t('a11y.fallbackNote')}</p>
      </div>

      <div className="setting-block">
        <h3>{t('a11y.textSize')}</h3>
        <div className="segmented" role="group" aria-label={t('a11y.textSize')}>
          {[
            [1, t('a11y.textNormal')],
            [1.2, t('a11y.textLarge')],
            [1.4, t('a11y.textLarger')],
          ].map(([val, label]) => (
            <button
              key={val}
              type="button"
              className={Number(settings.textScale) === val ? 'active' : ''}
              aria-pressed={Number(settings.textScale) === val}
              onClick={() => updateSettings({ textScale: val })}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="setting-block">
        <Toggle
          id="a11y-senior"
          label={t('a11y.seniorMode')}
          hint={t('a11y.seniorHint')}
          checked={settings.seniorMode}
          onChange={(v) => updateSettings({ seniorMode: v, ...(v ? { textScale: Math.max(1.2, Number(settings.textScale)), reducedMotion: true } : {}) })}
        />
        <Toggle
          id="a11y-contrast"
          label={t('a11y.highContrast')}
          checked={settings.highContrast}
          onChange={(v) => updateSettings({ highContrast: v })}
        />
        <Toggle
          id="a11y-motion"
          label={t('a11y.reducedMotion')}
          checked={settings.reducedMotion}
          onChange={(v) => updateSettings({ reducedMotion: v })}
        />
        <Toggle
          id="a11y-voice"
          label={t('a11y.voiceOutput')}
          hint={t('a11y.voiceHint')}
          checked={settings.voiceOutput}
          onChange={(v) => updateSettings({ voiceOutput: v })}
        />
      </div>

      <div className="notice-box">
        <Accessibility size={18} aria-hidden="true" />
        <div>
          <strong>{t('a11y.quickTitle')}</strong>
          <p className="small">{t('a11y.quickNote')}</p>
        </div>
      </div>
    </Modal>
  );
}
