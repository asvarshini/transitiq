import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { KeyRound, LogIn, UserPlus } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export default function AuthPage() {
  const { t } = useTranslation();
  const { user, login, register, logout } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [mode, setMode] = useState(location.state?.mode === 'register' ? 'register' : 'login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const after = location.state?.from || '/';

  const submit = async (e) => {
    e.preventDefault();
    setError(null);
    if (!EMAIL_RE.test(email.trim())) {
      setError(t('auth.errorEmail'));
      return;
    }
    if (mode === 'register' && name.trim().length < 2) {
      setError(t('auth.errorName'));
      return;
    }
    if (mode === 'register' && password.length < 8) {
      setError(t('auth.passwordHint'));
      return;
    }
    if (!password) {
      setError(t('auth.errorPassword'));
      return;
    }
    setBusy(true);
    try {
      if (mode === 'login') await login(email.trim(), password);
      else await register(name.trim(), email.trim(), password);
      toast(mode === 'login' ? t('auth.welcomeBack') : t('auth.createAccount'), 'success');
      navigate(after, { replace: true });
    } catch (err) {
      setError(err.message || (mode === 'login' ? t('auth.loginFailed') : t('auth.registerFailed')));
    } finally {
      setBusy(false);
    }
  };

  const fillDemo = (kind) => {
    setMode('login');
    setError(null);
    if (kind === 'admin') {
      setEmail('admin@transitiq.in');
      setPassword('Admin@123');
    } else {
      setEmail('demo@transitiq.in');
      setPassword('Demo@123');
    }
  };

  if (user) {
    return (
      <div className="page narrow-page">
        <div className="card auth-card">
          <h1>{t('auth.signedInTitle')}</h1>
          <p>{t('auth.signedInText', { name: user.name, email: user.email })}</p>
          <div className="row gap wrap">
            <Link to="/profile" className="btn btn-primary">{t('nav.profile')}</Link>
            <button type="button" className="btn btn-ghost" onClick={() => { logout(); toast(t('nav.signOut'), 'info'); }}>
              {t('nav.signOut')}
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="page narrow-page">
      <div className="auth-layout">
        <section className="card auth-card" aria-labelledby="auth-title">
          <h1 id="auth-title">{mode === 'login' ? t('auth.welcomeBack') : t('auth.createAccount')}</h1>
          <div className="segmented auth-tabs" role="tablist" aria-label={t('auth.signIn')}>
            <button type="button" role="tab" aria-selected={mode === 'login'} className={mode === 'login' ? 'active' : ''} onClick={() => { setMode('login'); setError(null); }}>
              {t('auth.signIn')}
            </button>
            <button type="button" role="tab" aria-selected={mode === 'register'} className={mode === 'register' ? 'active' : ''} onClick={() => { setMode('register'); setError(null); }}>
              {t('auth.register')}
            </button>
          </div>

          <form className="form-stack" onSubmit={submit} noValidate>
            {mode === 'register' && (
              <div className="field">
                <label htmlFor="auth-name" className="field-label">{t('auth.name')}</label>
                <input id="auth-name" type="text" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
            )}
            <div className="field">
              <label htmlFor="auth-email" className="field-label">{t('auth.email')}</label>
              <input id="auth-email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="auth-password" className="field-label">{t('auth.password')}</label>
              <input
                id="auth-password"
                type="password"
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                aria-describedby="auth-pw-hint"
                required
              />
              <span id="auth-pw-hint" className="muted small">{t('auth.passwordHint')}</span>
            </div>
            {error && <p className="form-error" role="alert">{error}</p>}
            <button type="submit" className="btn btn-primary btn-lg" disabled={busy}>
              {mode === 'login' ? <LogIn size={17} aria-hidden="true" /> : <UserPlus size={17} aria-hidden="true" />}
              {busy ? t('general.loading') : mode === 'login' ? t('auth.loginBtn') : t('auth.registerBtn')}
            </button>
          </form>
          <p className="muted small">{t('auth.guestNote')}</p>
          <p className="small">
            {mode === 'login' ? t('auth.noAccount') : t('auth.haveAccount')}{' '}
            <button type="button" className="link-btn" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(null); }}>
              {mode === 'login' ? t('auth.register') : t('auth.signIn')}
            </button>
          </p>
        </section>

        <aside className="card auth-demo">
          <h2 className="card-title"><KeyRound size={18} aria-hidden="true" /> {t('auth.demoTitle')}</h2>
          <p className="small">{t('auth.demoNote')}</p>
          <dl className="demo-list">
            <div>
              <dt>{t('auth.demoUser')}</dt>
              <dd><code>demo@transitiq.in</code> / <code>Demo@123</code></dd>
            </div>
            <div>
              <dt>{t('auth.demoAdmin')}</dt>
              <dd><code>admin@transitiq.in</code> / <code>Admin@123</code></dd>
            </div>
          </dl>
          <div className="row gap wrap">
            <button type="button" className="btn btn-small btn-ghost" onClick={() => fillDemo('user')}>{t('auth.fillDemo')}</button>
            <button type="button" className="btn btn-small btn-ghost" onClick={() => fillDemo('admin')}>{t('auth.fillDemoAdmin')}</button>
          </div>
          <p className="muted small">{t('auth.demoSecurity')}</p>
        </aside>
      </div>
    </div>
  );
}
