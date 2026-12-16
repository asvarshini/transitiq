import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { motion, useReducedMotion } from 'framer-motion';
import {
  Accessibility, Bot, Bus, Database, Globe2, Languages, MapPinned, MessageSquareWarning, Route as RouteIcon, ShieldCheck,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import Planner from '../components/Planner';
import { useSettings } from '../context/SettingsContext';

export default function HomePage() {
  const { t } = useTranslation();
  const location = useLocation();
  const reduceMotion = useReducedMotion();
  const { settings } = useSettings();

  useEffect(() => {
    if (location.hash === '#planner') {
      setTimeout(() => {
        const el = document.getElementById('planner');
        if (el) el.scrollIntoView({ behavior: settings.reducedMotion ? 'auto' : 'smooth', block: 'start' });
      }, 60);
    }
  }, [location.hash, location.key, settings.reducedMotion]);

  const features = [
    { icon: RouteIcon, title: t('features.f1Title'), text: t('features.f1Text') },
    { icon: Accessibility, title: t('features.f2Title'), text: t('features.f2Text') },
    { icon: Languages, title: t('features.f3Title'), text: t('features.f3Text') },
    { icon: Bot, title: t('features.f4Title'), text: t('features.f4Text') },
    { icon: MessageSquareWarning, title: t('features.f5Title'), text: t('features.f5Text') },
    { icon: Database, title: t('features.f6Title'), text: t('features.f6Text') },
  ];

  const anim = (delay = 0) =>
    reduceMotion || settings.reducedMotion
      ? {}
      : { initial: { opacity: 0, y: 14 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.4, delay } };

  return (
    <div className="page">
      <section className="hero">
        <div className="hero-bg" aria-hidden="true" />
        <div className="hero-inner">
          <motion.div className="hero-copy" {...anim(0)}>
            <span className="hero-kicker">
              <MapPinned size={15} aria-hidden="true" /> {t('hero.kicker')}
            </span>
            <h1>{t('hero.title')}</h1>
            <p className="hero-sub">{t('hero.subtitle')}</p>
            <div className="hero-actions">
              <a href="#planner" className="btn btn-primary btn-lg">
                <RouteIcon size={18} aria-hidden="true" /> {t('hero.ctaPlan')}
              </a>
              <Link to="/assistant" className="btn btn-ghost btn-lg on-dark">
                <Bot size={18} aria-hidden="true" /> {t('hero.ctaAssistant')}
              </Link>
            </div>
            <ul className="hero-chips">
              <li><MapPinned size={14} aria-hidden="true" /> {t('hero.chipKarnataka')}</li>
              <li><Globe2 size={14} aria-hidden="true" /> {t('hero.chipLanguages')}</li>
              <li><Accessibility size={14} aria-hidden="true" /> {t('hero.chipAccessible')}</li>
              <li><ShieldCheck size={14} aria-hidden="true" /> {t('hero.chipTransparent')}</li>
            </ul>
          </motion.div>
          <motion.div className="hero-art" {...anim(0.1)} aria-hidden="true">
            <svg viewBox="0 0 420 300" className="route-svg" role="presentation">
              <defs>
                <linearGradient id="heroLine" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stopColor="#22d3ee" />
                  <stop offset="55%" stopColor="#3b82f6" />
                  <stop offset="100%" stopColor="#2dd4bf" />
                </linearGradient>
              </defs>
              <path className="route-path faint" d="M30 240 C 100 190, 140 120, 220 110 S 330 90, 390 40" />
              <motion.path
                className="route-path"
                d="M30 240 C 100 190, 140 120, 220 110 S 330 90, 390 40"
                initial={reduceMotion ? false : { pathLength: 0 }}
                animate={{ pathLength: 1 }}
                transition={{ duration: 1.6, ease: 'easeInOut' }}
              />
              {[
                [30, 240, 'start'],
                [220, 110, 'mid'],
                [390, 40, 'end'],
              ].map(([cx, cy, kind], i) => (
                <g key={kind}>
                  <motion.circle
                    cx={cx}
                    cy={cy}
                    r={kind === 'mid' ? 7 : 9}
                    className={`hero-node node-${kind}`}
                    initial={reduceMotion ? false : { scale: 0 }}
                    animate={{ scale: 1 }}
                    transition={{ delay: 0.4 + i * 0.35, type: 'spring', stiffness: 240, damping: 14 }}
                  />
                  <circle cx={cx} cy={cy} r={16} className="hero-node-ring" />
                </g>
              ))}
              <text x="52" y="252" className="hero-svg-label">Bengaluru</text>
              <text x="162" y="92" className="hero-svg-label">Mysuru</text>
              <text x="318" y="32" className="hero-svg-label">Mangaluru</text>
            </svg>
            <div className="hero-card hero-card-1">
              <span className="hero-card-mode"><Bus size={15} /> KSRTC · demo</span>
              <strong>2 h 50 min</strong>
              <span className="hero-card-sub">₹235 · 0 transfers</span>
            </div>
            <div className="hero-card hero-card-2">
              <span className="hero-card-mode">♪ {t('hero.voiceChip')}</span>
              <span className="hero-card-sub">{t('hero.voiceChipSub')}</span>
            </div>
          </motion.div>
        </div>
      </section>

      <main id="main-content" className="main-content">
        <Planner />

        <section className="features-section" aria-labelledby="features-title">
          <h2 id="features-title" className="section-title center">{t('features.title')}</h2>
          <div className="feature-grid">
            {features.map((f) => (
              <article key={f.title} className="feature-card card">
                <span className="feature-icon" aria-hidden="true"><f.icon size={20} /></span>
                <h3>{f.title}</h3>
                <p>{f.text}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="data-section card" aria-labelledby="data-title">
          <h2 id="data-title" className="section-title">{t('data.title')}</h2>
          <div className="data-cols">
            <p>{t('data.p1')}</p>
            <p>{t('data.p2')}</p>
            <p>{t('data.p3')}</p>
          </div>
        </section>
      </main>

      <footer className="footer">
        <div className="footer-inner">
          <span className="brand small">
            <span className="brand-mark" aria-hidden="true"><Bus size={15} /></span>
            <span className="brand-text">TRANSIT<span>IQ</span></span>
          </span>
          <p className="small">{t('general.footer')}</p>
        </div>
      </footer>
    </div>
  );
}
