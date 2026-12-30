import { PageHeader } from './ui';
import { useLanguage } from '../i18n/LanguageContext';

export default function DashboardWelcomeBanner({ eyebrow, title, description, actions, label }) {
  const { t } = useLanguage();
  return <section className="dashboard-welcome-banner contractor-welcome" aria-label={t(label || 'Workspace overview')}>
    <PageHeader
      eyebrow={typeof eyebrow === 'string' ? t(eyebrow) : eyebrow}
      title={title}
      description={typeof description === 'string' ? t(description) : description}
      actions={actions}
    />
  </section>;
}
