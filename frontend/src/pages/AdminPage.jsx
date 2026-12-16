import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity, AlertTriangle, Database, FileUp, RefreshCw, Shield, Users, Route as RouteIcon, MessageSquareWarning,
} from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { ACCESS_STATUS_KEY, formatDateTime } from '../utils';

function BarList({ title, items, valueLabel }) {
  const max = Math.max(1, ...items.map((i) => i.value));
  if (!items.length) return null;
  return (
    <div className="bar-block">
      <h4>{title}</h4>
      <ul className="bar-list">
        {items.map((item) => (
          <li key={item.label} className="bar-row">
            <span className="bar-label" title={item.label}>{item.label}</span>
            <span className="bar-track" aria-hidden="true"><span className="bar-fill" style={{ width: `${Math.max(3, (item.value / max) * 100)}%` }} /></span>
            <span className="bar-value">{item.value}{valueLabel || ''}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function AdminPage() {
  const { t, i18n } = useTranslation();
  const { user, isAdmin } = useAuth();
  const { toast } = useToast();
  const [stats, setStats] = useState(null);
  const [reports, setReports] = useState([]);
  const [users, setUsers] = useState([]);
  const [imports, setImports] = useState([]);
  const [errors, setErrors] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [reportFilter, setReportFilter] = useState('');
  const [statusEdits, setStatusEdits] = useState({});
  const [gtfsFile, setGtfsFile] = useState(null);
  const [importing, setImporting] = useState(false);
  const [importMsg, setImportMsg] = useState(null);

  const load = useCallback(async () => {
    if (!isAdmin) return;
    setLoading(true);
    setError(null);
    try {
      const [st, rep, usr, imp, errs] = await Promise.all([
        api.admin.stats(),
        api.admin.reports({ status: reportFilter, limit: 100 }),
        api.admin.users({ limit: 20 }),
        api.admin.gtfsImports(),
        api.admin.errors(),
      ]);
      setStats(st);
      setReports(rep.items || []);
      setUsers(usr.items || []);
      setImports(imp.items || []);
      setErrors(errs.items || []);
      setStatusEdits({});
    } catch (e) {
      setError(e.message || t('general.error'));
    } finally {
      setLoading(false);
    }
  }, [isAdmin, reportFilter, t]);

  useEffect(() => {
    load();
  }, [load]);

  const accLabelKey = (status) => ACCESS_STATUS_KEY[status] || 'unknown';

  const accItems = useMemo(() => {
    const by = stats?.accessibility_quality?.stops_by_status || {};
    return Object.entries(by).map(([k, v]) => ({ label: t(`route.${accLabelKey(k)}`), value: v }));
  }, [stats, t]);

  const categoryItems = useMemo(
    () => (stats?.reports?.by_category || []).map((c) => ({ label: c.label, value: c.count })),
    [stats],
  );

  const updateStatus = async (report) => {
    const next = statusEdits[report.id] || report.status;
    try {
      const res = await api.admin.updateReport(report.id, next);
      toast(t('admin.statusUpdated'), 'success');
      if (res.alert_created) toast(t('admin.alertCreated'), 'info');
      load();
    } catch (e) {
      toast(e.message || t('general.error'), 'error');
    }
  };

  const doImport = async (e) => {
    e.preventDefault();
    if (!gtfsFile) {
      toast(t('admin.chooseZip'), 'info');
      return;
    }
    const fd = new FormData();
    fd.append('file', gtfsFile);
    setImporting(true);
    setImportMsg(null);
    try {
      const res = await api.admin.gtfsImport(fd);
      setImportMsg(res.message);
      toast(t('admin.importDone'), 'success');
      setGtfsFile(null);
      const input = document.getElementById('gtfs-file');
      if (input) input.value = '';
      load();
    } catch (err) {
      toast(err.message || t('general.error'), 'error');
      setImportMsg(err.message || t('general.error'));
    } finally {
      setImporting(false);
    }
  };

  if (!user) {
    return (
      <div className="page narrow-page">
        <div className="card empty-state">
          <Shield size={28} aria-hidden="true" />
          <h1>{t('admin.title')}</h1>
          <p>{t('admin.accessDenied')}</p>
          <Link to="/auth" className="btn btn-primary">{t('nav.signIn')}</Link>
        </div>
      </div>
    );
  }
  if (!isAdmin) {
    return (
      <div className="page narrow-page">
        <div className="card empty-state">
          <Shield size={28} aria-hidden="true" />
          <h1>{t('admin.title')}</h1>
          <p>{t('admin.accessDenied')}</p>
        </div>
      </div>
    );
  }

  const u = stats?.users || {};
  const j = stats?.journeys || {};
  const r = stats?.reports || {};
  const feed = stats?.transport_feeds || {};
  const health = stats?.system_health || {};

  return (
    <div className="page narrow-page admin-page">
      <div className="page-head">
        <div>
          <h1><Shield size={26} aria-hidden="true" /> {t('admin.title')}</h1>
          <p className="section-sub">{t('admin.subtitle')}</p>
        </div>
        <button type="button" className="btn btn-small btn-ghost" onClick={load} disabled={loading}>
          <RefreshCw size={15} className={loading ? 'spin' : ''} aria-hidden="true" /> {t('admin.refresh')}
        </button>
      </div>

      {error && <div className="alert alert-error" role="alert">{error}</div>}
      {stats?.demo_data_notice && <div className="alert alert-info" role="status"><Database size={17} aria-hidden="true" /> <span>{stats.demo_data_notice}</span></div>}

      {loading && !stats && <div className="skeleton line w100" role="status" aria-label={t('general.loading')} />}

      {stats && (
        <>
          <div className="stat-grid">
            <div className="stat-card"><span className="stat-icon"><Users size={18} /></span><span className="stat-value">{u.total}</span><span className="stat-label">{t('admin.users')}</span></div>
            <div className="stat-card"><span className="stat-icon"><Users size={18} /></span><span className="stat-value">{u.new_last_7_days}</span><span className="stat-label">{t('admin.newUsers7d')}</span></div>
            <div className="stat-card"><span className="stat-icon"><RouteIcon size={18} /></span><span className="stat-value">{j.searches_total}</span><span className="stat-label">{t('admin.searches')}</span></div>
            <div className="stat-card"><span className="stat-icon"><Activity size={18} /></span><span className="stat-value">{j.average_routes_returned}</span><span className="stat-label">{t('admin.avgRoutes')}</span></div>
            <div className="stat-card"><span className="stat-icon"><RouteIcon size={18} /></span><span className="stat-value">{j.saved_journeys_total}</span><span className="stat-label">{t('admin.saved')}</span></div>
            <div className="stat-card"><span className="stat-icon"><MessageSquareWarning size={18} /></span><span className="stat-value">{r.total}</span><span className="stat-label">{t('admin.reportsTotal')}</span></div>
            <div className="stat-card"><span className="stat-icon warn"><AlertTriangle size={18} /></span><span className="stat-value">{r.pending}</span><span className="stat-label">{t('admin.pendingReports')}</span></div>
            <div className="stat-card"><span className="stat-icon ok"><Shield size={18} /></span><span className="stat-value">{r.verified}</span><span className="stat-label">{t('admin.verifiedReports')}</span></div>
          </div>

          <div className="admin-grid">
            <section className="card">
              <h2 className="card-title">{t('admin.topDestinations')}</h2>
              <BarList items={(j.top_destinations || []).map((d) => ({ label: d.name, value: d.count }))} />
              {(!j.top_destinations || j.top_destinations.length === 0) && <p className="muted small">{t('admin.noData')}</p>}
              <h2 className="card-title">{t('admin.topSources')}</h2>
              <BarList items={(j.top_sources || []).map((d) => ({ label: d.name, value: d.count }))} />
            </section>

            <section className="card">
              <h2 className="card-title">{t('admin.popularRoutes')}</h2>
              <BarList items={(j.popular_routes || []).map((d) => ({ label: d.route, value: d.count }))} />
              {(!j.popular_routes || j.popular_routes.length === 0) && <p className="muted small">{t('admin.noData')}</p>}
              <h2 className="card-title">{t('admin.reportCategories')}</h2>
              <BarList items={categoryItems} />
            </section>

            <section className="card">
              <h2 className="card-title">{t('admin.accessibilityQuality')}</h2>
              <BarList items={accItems} />
              <p className="muted small">{stats.accessibility_quality?.note}</p>
            </section>

            <section className="card">
              <h2 className="card-title">{t('admin.feedStatus')}</h2>
              <div className="kv-grid">
                <div><span className="muted small">{t('admin.dataset')}</span><strong>{feed.label}</strong></div>
                <div><span className="muted small">{t('admin.stopsRoutes')}</span><strong>{feed.network?.stops} / {feed.network?.routes}</strong></div>
                <div><span className="muted small">{t('admin.routesByMode')}</span><strong>{Object.entries(feed.route_modes || {}).map(([k, v]) => `${k}: ${v}`).join(', ')}</strong></div>
                <div><span className="muted small">{t('admin.dataSources')}</span><strong>{Object.entries(feed.route_sources || {}).map(([k, v]) => `${k}: ${v}`).join(', ')}</strong></div>
                <div><span className="muted small">{t('admin.lastUpdated')}</span><strong>{formatDateTime(feed.last_updated, i18n.language)}</strong></div>
                <div><span className="muted small">{t('admin.alerts')}</span><strong>{feed.active_alerts} ({feed.demo_alerts} demo)</strong></div>
              </div>
              <p className="small"><span className="chip subtle warn">{t('admin.realtimeOff')}</span></p>
            </section>

            <section className="card">
              <h2 className="card-title">{t('admin.systemHealth')}</h2>
              <div className="kv-grid">
                <div><span className="muted small">{t('admin.status')}</span><strong className="ok-text">{health.status}</strong></div>
                <div><span className="muted small">{t('admin.database')}</span><strong>{health.database}</strong></div>
                <div><span className="muted small">{t('admin.assistant')}</span><strong>{health.assistant_provider}</strong></div>
                <div><span className="muted small">{t('admin.geocoding')}</span><strong>{health.geocoding_provider}</strong></div>
                <div><span className="muted small">{t('admin.serverTime')}</span><strong>{formatDateTime(health.server_time, i18n.language)}</strong></div>
              </div>
              <h2 className="card-title">{t('admin.apiErrors')} ({stats.api_errors?.total_logged})</h2>
              {errors.length === 0 ? <p className="muted small">{t('admin.noData')}</p> : (
                <ul className="mini-list">
                  {errors.slice(0, 8).map((e) => (
                    <li key={e.id}><code>{e.status_code}</code> {e.method} {e.path} <span className="muted small">· {formatDateTime(e.created_at, i18n.language)}</span></li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card">
              <h2 className="card-title"><FileUp size={18} aria-hidden="true" /> {t('admin.gtfsImport')}</h2>
              <p className="muted small">{t('admin.gtfsHint')}</p>
              <form className="form-stack" onSubmit={doImport}>
                <input
                  id="gtfs-file"
                  type="file"
                  accept=".zip,application/zip"
                  onChange={(e) => setGtfsFile(e.target.files?.[0] || null)}
                  aria-label={t('admin.gtfsImport')}
                />
                <button type="submit" className="btn btn-primary btn-small" disabled={importing}>
                  {importing ? t('admin.importing') : t('admin.importBtn')}
                </button>
              </form>
              {importMsg && <div className="alert alert-info small" role="status">{importMsg}</div>}
              <h4>{t('admin.importHistory')}</h4>
              {imports.length === 0 ? <p className="muted small">{t('admin.noData')}</p> : (
                <ul className="mini-list">
                  {imports.slice(0, 5).map((imp) => (
                    <li key={imp.id}>
                      <strong>{imp.filename}</strong> — {imp.stops_imported} stops, {imp.routes_imported} routes · {formatDateTime(imp.created_at, i18n.language)}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </div>

          <section className="card">
            <div className="list-head">
              <h2 className="card-title"><MessageSquareWarning size={18} aria-hidden="true" /> {t('admin.moderation')}</h2>
              <div className="filter-inline">
                <label className="sr-only" htmlFor="admin-report-filter">{t('community.filterStatus')}</label>
                <select id="admin-report-filter" value={reportFilter} onChange={(e) => setReportFilter(e.target.value)}>
                  <option value="">{t('community.allStatuses')}</option>
                  {['pending', 'under_review', 'verified', 'resolved', 'rejected'].map((s) => (
                    <option key={s} value={s}>{t(`community.status_${s}`)}</option>
                  ))}
                </select>
              </div>
            </div>
            {reports.length === 0 ? <p className="muted small">{t('admin.noData')}</p> : (
              <div className="admin-reports">
                {reports.map((rep) => (
                  <article key={rep.id} className="admin-report-item">
                    <div className="report-head">
                      <span className="chip category-chip">{t(`community.cat_${rep.category}`)}</span>
                      <span className={`chip status-chip status-${rep.status}`}>{t(`community.status_${rep.status}`)}</span>
                    </div>
                    <p>{rep.description}</p>
                    <p className="small muted">
                      {rep.location_name} · {formatDateTime(rep.created_at, i18n.language)} · {t('admin.reporter')}: {rep.reporter ? `${rep.reporter.name} (${rep.reporter.email})` : t('general.guest')}
                    </p>
                    <p className="small">
                      {t('admin.votes')}: {rep.confirm_count} ✓ / {rep.disagree_count} ✗ · {t('admin.flags')}: {rep.flag_count}
                      {rep.is_demo ? ` · ${t('community.demoReport')}` : ''}
                    </p>
                    <div className="row gap wrap">
                      <label className="sr-only" htmlFor={`status-${rep.id}`}>{t('admin.status')}</label>
                      <select
                        id={`status-${rep.id}`}
                        value={statusEdits[rep.id] ?? rep.status}
                        onChange={(e) => setStatusEdits((prev) => ({ ...prev, [rep.id]: e.target.value }))}
                      >
                        {['pending', 'under_review', 'verified', 'resolved', 'rejected'].map((s) => (
                          <option key={s} value={s}>{t(`community.status_${s}`)}</option>
                        ))}
                      </select>
                      <button type="button" className="btn btn-small btn-primary" onClick={() => updateStatus(rep)}>{t('admin.saveStatus')}</button>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>

          <section className="card">
            <h2 className="card-title"><Users size={18} aria-hidden="true" /> {t('admin.usersList')}</h2>
            <div className="table-scroll">
              <table className="data-table">
                <thead><tr><th>{t('auth.name')}</th><th>{t('auth.email')}</th><th>{t('profile.role')}</th><th>{t('admin.joined')}</th></tr></thead>
                <tbody>
                  {users.map((usr) => (
                    <tr key={usr.id}>
                      <td>{usr.name}</td>
                      <td>{usr.email}</td>
                      <td>{usr.role}</td>
                      <td>{formatDateTime(usr.created_at, i18n.language)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  );
}
