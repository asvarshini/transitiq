import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import {
  Accessibility, Bell, Bus, Check, LogIn, LogOut, Menu, Moon, Route, Shield, Sun, User as UserIcon, X,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useSettings } from '../context/SettingsContext';
import LanguageSelector from './LanguageSelector';

export default function Navbar({ onOpenA11y }) {
  const { t } = useTranslation();
  const { settings, updateSettings } = useSettings();
  const { user, logout, isAdmin } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [menuOpen, setMenuOpen] = useState(false);
  const [bellOpen, setBellOpen] = useState(false);
  const [notes, setNotes] = useState({ items: [], unread_count: 0 });
  const popRef = useRef(null);
  const prevUnread = useRef(0);

  const loadNotes = useCallback(() => {
    if (!user) {
      setNotes({ items: [], unread_count: 0 });
      return;
    }
    api.notifications
      .list()
      .then((res) => {
        const next = res || { items: [], unread_count: 0 };
        if (
          typeof Notification !== 'undefined' &&
          Notification.permission === 'granted' &&
          next.unread_count > prevUnread.current &&
          next.items.length
        ) {
          try {
            new Notification(next.items[0].title, { body: next.items[0].body });
          } catch {
            /* ignore */
          }
        }
        prevUnread.current = next.unread_count;
        setNotes(next);
      })
      .catch(() => {});
  }, [user]);

  useEffect(() => {
    setMenuOpen(false);
    setBellOpen(false);
    loadNotes();
  }, [location.pathname, loadNotes]);

  useEffect(() => {
    if (!bellOpen) return undefined;
    const onDoc = (e) => {
      if (popRef.current && !popRef.current.contains(e.target)) setBellOpen(false);
    };
    document.addEventListener('mousedown', onDoc);
    return () => document.removeEventListener('mousedown', onDoc);
  }, [bellOpen]);

  const handlePlanClick = (e) => {
    if (location.pathname === '/') {
      const el = document.getElementById('planner');
      if (el) {
        e.preventDefault();
        el.scrollIntoView({ behavior: settings.reducedMotion ? 'auto' : 'smooth', block: 'start' });
      }
    }
    setMenuOpen(false);
  };

  const markRead = async (id) => {
    try {
      await api.notifications.read(id);
      loadNotes();
    } catch {
      /* ignore */
    }
  };

  const handleLogout = () => {
    logout();
    setMenuOpen(false);
    navigate('/');
  };

  const links = [
    { to: '/', label: t('nav.home'), end: true },
    { to: '/#planner', label: t('nav.plan'), plan: true },
    { to: '/assistant', label: t('nav.assistant') },
    { to: '/community', label: t('nav.community') },
  ];

  return (
    <header className="navbar">
      <a href="#main-content" className="skip-link">{t('nav.skipToContent')}</a>
      <div className="nav-inner">
        <Link to="/" className="brand" onClick={() => setMenuOpen(false)}>
          <span className="brand-mark" aria-hidden="true"><Bus size={19} /></span>
          <span className="brand-text">TRANSIT<span>IQ</span></span>
        </Link>

        <button
          type="button"
          className="icon-btn nav-toggle"
          onClick={() => setMenuOpen((v) => !v)}
          aria-label={t('nav.menu')}
          aria-expanded={menuOpen}
          aria-controls="main-nav"
        >
          {menuOpen ? <X size={22} aria-hidden="true" /> : <Menu size={22} aria-hidden="true" />}
        </button>

        <nav id="main-nav" className={`nav-links ${menuOpen ? 'open' : ''}`} aria-label={t('nav.menu')}>
          {links.map((l) =>
            l.plan ? (
              <Link key={l.to} to="/#planner" className="nav-link" onClick={handlePlanClick}>
                <Route size={16} aria-hidden="true" /> {l.label}
              </Link>
            ) : (
              <NavLink key={l.to} to={l.to} end={l.end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                {l.label}
              </NavLink>
            ),
          )}
          {isAdmin && (
            <NavLink to="/admin" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <Shield size={16} aria-hidden="true" /> {t('nav.admin')}
            </NavLink>
          )}

          <div className="nav-tools">
            <LanguageSelector compact />
            <button
              type="button"
              className="icon-btn"
              onClick={() => updateSettings({ theme: settings.theme === 'dark' ? 'light' : 'dark' })}
              aria-label={t('nav.theme')}
              title={t('nav.theme')}
            >
              {settings.theme === 'dark' ? <Sun size={18} aria-hidden="true" /> : <Moon size={18} aria-hidden="true" />}
            </button>
            <button
              type="button"
              className="icon-btn"
              onClick={onOpenA11y}
              aria-label={t('nav.accessibility')}
              title={t('nav.accessibility')}
            >
              <Accessibility size={18} aria-hidden="true" />
            </button>

            {user && (
              <div className="notif-wrap" ref={popRef}>
                <button
                  type="button"
                  className="icon-btn notif-btn"
                  onClick={() => setBellOpen((v) => !v)}
                  aria-label={`${t('nav.notifications')} (${notes.unread_count})`}
                  aria-expanded={bellOpen}
                >
                  <Bell size={18} aria-hidden="true" />
                  {notes.unread_count > 0 && <span className="notif-dot" aria-hidden="true">{notes.unread_count > 9 ? '9+' : notes.unread_count}</span>}
                </button>
                {bellOpen && (
                  <div className="notif-pop" role="dialog" aria-label={t('notifications.title')}>
                    <div className="notif-pop-head">
                      <strong>{t('notifications.title')}</strong>
                      <Link to="/profile?tab=notifications" className="small" onClick={() => setBellOpen(false)}>{t('profile.notifications')}</Link>
                    </div>
                    {notes.items.length === 0 ? (
                      <p className="muted small notif-empty">{t('notifications.empty')}</p>
                    ) : (
                      <ul className="notif-list">
                        {notes.items.slice(0, 6).map((n) => (
                          <li key={n.id} className={`notif-item ${n.read ? '' : 'unread'}`}>
                            <div className="notif-item-main">
                              <strong>{n.title}</strong>
                              <p className="small">{n.body}</p>
                            </div>
                            {!n.read && (
                              <button type="button" className="icon-btn small" onClick={() => markRead(n.id)} aria-label={t('notifications.markRead')} title={t('notifications.markRead')}>
                                <Check size={15} aria-hidden="true" />
                              </button>
                            )}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}
              </div>
            )}

            {user ? (
              <>
                <Link to="/profile" className="nav-user" title={t('nav.profile')}>
                  <UserIcon size={16} aria-hidden="true" />
                  <span>{user.name}</span>
                </Link>
                <button type="button" className="btn btn-small btn-ghost" onClick={handleLogout}>
                  <LogOut size={15} aria-hidden="true" /> {t('nav.signOut')}
                </button>
              </>
            ) : (
              <Link to="/auth" className="btn btn-small btn-primary">
                <LogIn size={15} aria-hidden="true" /> {t('nav.signIn')}
              </Link>
            )}
          </div>
        </nav>
      </div>
    </header>
  );
}
