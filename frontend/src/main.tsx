import { lazy, StrictMode, Suspense, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { CalendarCheck2, CalendarDays, House, ListOrdered, Menu, Moon, Search, Scissors, Sun, Users, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import './i18n';
import './styles.css';
import './upgrade.css';
import './release.css';
import { PublicQueue, Tracking } from './Public';
import { CustomerSite, QueueDisplay } from './CustomerSite';
import { BookingWizard } from './BookingWizard';
import { Loading } from './ui';
import { ReleaseFeedback } from './feedback';

const Admin = lazy(() => import('./admin/Admin'));
const entries = [
  { path: '/', label: 'home', icon: House },
  { path: '/services', label: 'services', icon: Scissors },
  { path: '/team', label: 'specialists', icon: Users },
  { path: '/queue', label: 'walkIn', icon: ListOrdered },
  { path: '/track', label: 'track', icon: Search },
  { path: '/book', label: 'book', icon: CalendarDays },
];

function App() {
  const { t, i18n } = useTranslation();
  const path = location.pathname.replace(/\/$/, '') || '/';
  const [menu, setMenu] = useState(false);
  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem('sb-theme');
    return saved === 'dark' || (!saved && matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('sb-theme', theme);
  }, [theme]);
  useEffect(() => {
    document.documentElement.lang = i18n.language;
    localStorage.setItem('sb-language', i18n.language);
  }, [i18n.language]);
  return <>
    <a className="skip-link" href="#main">{t('skip')}</a>
    <header className="site-header" onKeyDown={(event) => {
      if (menu && event.key === 'Escape') { setMenu(false); document.getElementById('menu-button')?.focus(); }
    }}>
      <div className="container header-content">
        <a href="/" className="brand"><span className="brand-icon"><CalendarCheck2 size={22} aria-hidden="true" /></span><span>SmartBooking</span></a>
        {path !== '/admin' && <nav id="public-navigation" className={'public-nav' + (menu ? ' menu-open' : '')}
          aria-label={t('tagline')}>
          {entries.map(({ path: href, label, icon: Icon }) =>
            <a key={href} href={href} aria-current={path === href ? 'page' : undefined}>
              <Icon size={17} aria-hidden="true" />{t(label)}</a>)}
        </nav>}
        <div className="preferences">
          <div className="languages" role="group" aria-label="Language / Dil">
            <button type="button" lang="en" aria-label="English" aria-pressed={i18n.language === 'en'} onClick={() => void i18n.changeLanguage('en')}>EN</button>
            <button type="button" lang="az" aria-label="Azərbaycanca" aria-pressed={i18n.language === 'az'} onClick={() => void i18n.changeLanguage('az')}>AZ</button>
          </div>
          <button type="button" className="icon-button" aria-label={t(theme === 'dark' ? 'light' : 'dark')}
            onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}>
            {theme === 'dark' ? <Sun size={20} aria-hidden="true" /> : <Moon size={20} aria-hidden="true" />}
          </button>
          {path !== '/admin' && <button type="button" className="icon-button menu-button" id="menu-button"
            aria-controls="public-navigation" aria-expanded={menu} aria-label={t('menu')} onClick={() => setMenu(!menu)}>
            {menu ? <X size={20} aria-hidden="true" /> : <Menu size={20} aria-hidden="true" />}
          </button>}
        </div>
      </div>
    </header>
    {path === '/admin' ? <Suspense fallback={<main id="main" className="container"><Loading /></main>}><Admin /></Suspense>
      : path === '/track' ? <Tracking /> : path === '/book' ? <BookingWizard />
        : path === '/queue' ? <PublicQueue /> : path === '/display' ? <QueueDisplay full />
          : <CustomerSite page={path === '/services' ? 'services' : path === '/team' ? 'team' : 'home'} />}
    <footer className="site-footer"><div className="container between"><a className="footer-brand" href="/">SmartBooking</a>
      <nav aria-label={t('footerNav')} className="footer-nav">
        <a href="/#contact">{t('contact')}</a><a href="/display">{t('board')}</a><a href="/admin">{t('staffPortal')}</a>
      </nav></div></footer>
  </>;
}

createRoot(document.getElementById('root')!).render(<StrictMode><ReleaseFeedback><App /></ReleaseFeedback></StrictMode>);
