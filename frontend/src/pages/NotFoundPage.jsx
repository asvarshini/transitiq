import { Link } from 'react-router-dom';
import { Compass } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export default function NotFoundPage() {
  const { t } = useTranslation();
  return (
    <div className="page narrow-page">
      <div className="card empty-state">
        <Compass size={30} aria-hidden="true" />
        <h1>{t('general.notFound')}</h1>
        <p>{t('general.notFoundText')}</p>
        <Link to="/" className="btn btn-primary">{t('general.backHome')}</Link>
      </div>
    </div>
  );
}
