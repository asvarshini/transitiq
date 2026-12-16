import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Flag, ImagePlus, MapPin, ThumbsDown, ThumbsUp, MessageSquareWarning } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api } from '../api';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import LocationInput from '../components/LocationInput';
import { formatDateTime } from '../utils';

const CATEGORIES = [
  'broken_lift', 'broken_ramp', 'blocked_footpath', 'inaccessible_bus_stop', 'inaccessible_station',
  'stairs', 'crowding', 'delays', 'obstacles', 'other',
];
const STATUSES = ['pending', 'under_review', 'verified', 'resolved', 'rejected'];
const MAX_IMAGE = 2 * 1024 * 1024;
const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp'];

export default function CommunityPage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const { toast } = useToast();
  const navigate = useNavigate();

  const [reports, setReports] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');

  const [category, setCategory] = useState('');
  const [description, setDescription] = useState('');
  const [location, setLocation] = useState(null);
  const [image, setImage] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setListError(null);
    try {
      const res = await api.reports.list({ status: statusFilter, category: categoryFilter, limit: 50 });
      setReports(res.items || []);
      setTotal(res.total || 0);
    } catch (e) {
      setListError(e.message || t('general.error'));
    } finally {
      setLoading(false);
    }
  }, [statusFilter, categoryFilter, t]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const onFileChange = (e) => {
    const file = e.target.files?.[0] || null;
    setFormError(null);
    if (!file) {
      setImage(null);
      setImagePreview(null);
      return;
    }
    if (!IMAGE_TYPES.includes(file.type) || file.size > MAX_IMAGE) {
      setFormError(t('community.errorImage'));
      setImage(null);
      setImagePreview(null);
      e.target.value = '';
      return;
    }
    setImage(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const submitReport = async (e) => {
    e.preventDefault();
    setFormError(null);
    if (!category || !location || description.trim().length < 5) {
      setFormError(t('community.errorRequired'));
      return;
    }
    const fd = new FormData();
    fd.append('category', category);
    fd.append('description', description.trim());
    fd.append('location_name', location.name);
    if (location.lat != null && location.lon != null) {
      fd.append('lat', String(location.lat));
      fd.append('lon', String(location.lon));
    }
    if (image) fd.append('image', image);
    setSubmitting(true);
    try {
      await api.reports.create(fd);
      toast(t('community.submitted'), 'success');
      setCategory('');
      setDescription('');
      setLocation(null);
      setImage(null);
      setImagePreview(null);
      const fileInput = document.getElementById('report-photo');
      if (fileInput) fileInput.value = '';
      loadReports();
    } catch (err) {
      if (err.status === 429) setFormError(t('general.rateLimited'));
      else setFormError(err.message || t('general.error'));
    } finally {
      setSubmitting(false);
    }
  };

  const requireLogin = () => {
    if (user) return false;
    toast(t('community.signInToVote'), 'info', 4500);
    navigate('/auth');
    return true;
  };

  const vote = async (report, value) => {
    if (requireLogin()) return;
    try {
      const res = await api.reports.vote(report.id, value);
      setReports((prev) =>
        prev.map((r) => (r.id === report.id ? { ...r, confirm_count: res.confirm_count, disagree_count: res.disagree_count, my_vote: res.my_vote } : r)),
      );
    } catch (e) {
      toast(e.message || t('general.error'), 'error');
    }
  };

  const flag = async (report) => {
    if (requireLogin()) return;
    try {
      const res = await api.reports.flag(report.id);
      setReports((prev) => prev.map((r) => (r.id === report.id ? { ...r, flag_count: res.flag_count } : r)));
      toast(t('community.flagged'), 'success');
    } catch (e) {
      toast(e.message || t('general.error'), 'error');
    }
  };

  return (
    <div className="page narrow-page">
      <div className="page-head">
        <div>
          <h1><MessageSquareWarning size={26} aria-hidden="true" /> {t('community.title')}</h1>
          <p className="section-sub">{t('community.subtitle')}</p>
        </div>
      </div>

      <div className="community-layout">
        <section className="card" aria-labelledby="report-form-title">
          <h2 id="report-form-title" className="card-title">{t('community.formTitle')}</h2>
          <form className="form-stack" onSubmit={submitReport} noValidate>
            <div className="field">
              <label htmlFor="report-category" className="field-label">{t('community.category')}</label>
              <select id="report-category" value={category} onChange={(e) => setCategory(e.target.value)} required>
                <option value="">—</option>
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{t(`community.cat_${c}`)}</option>
                ))}
              </select>
            </div>
            <div className="field">
              <label htmlFor="report-location" className="field-label">{t('community.location')}</label>
              <LocationInput
                id="report-location"
                label={t('community.location')}
                value={location}
                onChange={setLocation}
                placeholder={t('community.locationPlaceholder')}
              />
            </div>
            <div className="field">
              <label htmlFor="report-description" className="field-label">{t('community.description')}</label>
              <textarea
                id="report-description"
                rows={3}
                maxLength={1000}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder={t('community.descriptionPlaceholder')}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="report-photo" className="field-label"><ImagePlus size={15} aria-hidden="true" /> {t('community.photo')}</label>
              <input id="report-photo" type="file" accept="image/jpeg,image/png,image/webp" onChange={onFileChange} />
              {imagePreview && <img src={imagePreview} alt="" className="report-preview" />}
            </div>
            {formError && <p className="form-error" role="alert">{formError}</p>}
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? t('community.submitting') : t('community.submit')}
            </button>
            <p className="muted small">{t('community.formNote')}</p>
          </form>
        </section>

        <section aria-labelledby="report-list-title">
          <div className="list-head">
            <h2 id="report-list-title" className="card-title">{t('community.listTitle')} <span className="muted small">({total})</span></h2>
            <div className="filter-inline">
              <label className="sr-only" htmlFor="rf-status">{t('community.filterStatus')}</label>
              <select id="rf-status" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
                <option value="">{t('community.allStatuses')}</option>
                {STATUSES.map((s) => (
                  <option key={s} value={s}>{t(`community.status_${s}`)}</option>
                ))}
              </select>
              <label className="sr-only" htmlFor="rf-cat">{t('community.filterCategory')}</label>
              <select id="rf-cat" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
                <option value="">{t('community.allCategories')}</option>
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>{t(`community.cat_${c}`)}</option>
                ))}
              </select>
            </div>
          </div>

          {loading && (
            <div className="skeleton-list" role="status" aria-label={t('general.loading')}>
              {[0, 1].map((i) => (
                <div key={i} className="route-card skeleton-card">
                  <div className="skeleton line w40" />
                  <div className="skeleton line w100" />
                  <div className="skeleton line w70" />
                </div>
              ))}
            </div>
          )}
          {listError && (
            <div className="alert alert-error" role="alert">
              {listError}
              <button type="button" className="btn btn-small btn-ghost" onClick={loadReports}>{t('general.retry')}</button>
            </div>
          )}
          {!loading && !listError && reports.length === 0 && (
            <div className="empty-state card"><p>{t('community.empty')}</p></div>
          )}

          <div className="report-list">
            {reports.map((r) => (
              <article key={r.id} className="report-card card">
                <div className="report-head">
                  <span className="chip category-chip">{t(`community.cat_${r.category}`)}</span>
                  <div className="chip-row">
                    {r.is_demo && <span className="chip subtle">{t('community.demoReport')}</span>}
                    <span className={`chip status-chip status-${r.status}`}>{t(`community.status_${r.status}`)}</span>
                  </div>
                </div>
                <p className="report-desc">{r.description}</p>
                <p className="report-loc small">
                  <MapPin size={14} aria-hidden="true" /> {r.location_name}
                  <span className="muted"> · {formatDateTime(r.created_at, i18n.language)}</span>
                </p>
                {r.image_url && (
                  <a href={r.image_url} target="_blank" rel="noreferrer" className="report-image-link">
                    <img src={r.image_url} alt={t('community.photoAlt')} className="report-image" loading="lazy" />
                  </a>
                )}
                <p className={`verify-label small ${r.verified ? 'verified' : ''}`}>
                  {r.verified ? t('community.verifiedByMod') : t('community.userReported')}
                </p>
                <div className="report-actions">
                  <button type="button" className={`btn btn-small ${r.my_vote === 'confirm' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => vote(r, 'confirm')} aria-pressed={r.my_vote === 'confirm'}>
                    <ThumbsUp size={14} aria-hidden="true" /> {t('community.confirm')} ({r.confirm_count})
                  </button>
                  <button type="button" className={`btn btn-small ${r.my_vote === 'disagree' ? 'btn-primary' : 'btn-ghost'}`} onClick={() => vote(r, 'disagree')} aria-pressed={r.my_vote === 'disagree'}>
                    <ThumbsDown size={14} aria-hidden="true" /> {t('community.disagree')} ({r.disagree_count})
                  </button>
                  <button type="button" className="btn btn-small btn-ghost" onClick={() => flag(r)}>
                    <Flag size={14} aria-hidden="true" /> {t('community.flag')} ({r.flag_count})
                  </button>
                </div>
              </article>
            ))}
          </div>
          {!user && <p className="muted small">{t('community.signInToVote')}</p>}
        </section>
      </div>
    </div>
  );
}
