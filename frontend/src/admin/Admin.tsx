import { useEffect, useState, type FormEvent } from 'react';
import { Bell, CalendarDays, ChartNoAxesCombined, ClipboardList, FileBarChart, HandCoins, ListOrdered,
  LogOut, PanelLeft, QrCode, Scissors, Settings, ShieldCheck, UserRound, UsersRound } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, useAction, useRemote } from '../api';
import type { Catalog, Session } from '../types';
import { ErrorMessage, Field, formData, Loading, RemoteState } from '../ui';
import { AuditPanel, Overview, QrPanel } from './Insights';
import { CatalogPanel, CustomersPanel } from './Settings';
import { CalendarPanel, QueuePanel } from './Visits';
import { BusinessPanel, DashboardPanel, NotificationsPanel, ReservationsPanel } from './Workspace';
import { FinancePanel } from './Finance';

const tabs = [
  { id: 'overview', label: 'dashboardNav', icon: ChartNoAxesCombined },
  { id: 'reservations', label: 'reservationsNav', icon: ClipboardList },
  { id: 'calendar', label: 'calendarNav', icon: CalendarDays },
  { id: 'queue', label: 'walkIn', icon: ListOrdered },
  { id: 'customers', label: 'customers', icon: UsersRound },
  { id: 'team', label: 'employeesNav', icon: UserRound, owner: true },
  { id: 'services', label: 'services', icon: Scissors, owner: true },
  { id: 'finance', label: 'finance', icon: HandCoins, owner: true },
  { id: 'reports', label: 'reports', icon: FileBarChart, owner: true },
  { id: 'notifications', label: 'notifications', icon: Bell, owner: true },
  { id: 'settings', label: 'settings', icon: Settings, owner: true },
  { id: 'audit', label: 'auditLog', icon: ShieldCheck, owner: true },
  { id: 'qr', label: 'qr', icon: QrCode },
] as const;
type Tab = typeof tabs[number]['id'];

function Login({ signedIn, message }: { signedIn: (user: Session) => void; message?: string }) {
  const { t } = useTranslation();
  const action = useAction();
  function submit(event: FormEvent<HTMLFormElement>) {
    const data = formData(event);
    void action.act(() => api<Session>('/auth/login', 'POST', { email: data.get('email'), password: data.get('password') }), signedIn);
  }
  return <main id="main" className="container narrow"><section className="card flow">
    <div className="card-title"><span className="tile-icon"><ShieldCheck size={23} /></span><h1>{t('loginTitle')}</h1></div>
    <p className="muted">{t('loginBody')}</p>
    <form className="flow" onSubmit={submit}>
      <Field label={t('email')}><input type="email" name="email" autoComplete="username" maxLength={254} required /></Field>
      <Field label={t('password')}><input type="password" name="password" autoComplete="current-password" maxLength={256} required /></Field>
      <ErrorMessage code={action.error || message} />
      <button type="submit" className="button primary" disabled={action.busy}>{t(action.busy ? 'loading' : 'signIn')}</button>
    </form>
  </section></main>;
}

function Workspace({ user, signOut }: { user: Session; signOut: () => void }) {
  const { t } = useTranslation();
  const owner = user.role === 'owner';
  const [tab, setTab] = useState<Tab>('overview');
  const [collapsed, setCollapsed] = useState(() => matchMedia('(max-width: 900px)').matches);
  const [version, setVersion] = useState(0);
  const reload = () => setVersion((current) => current + 1);
  const catalog = useRemote<Catalog>('/catalog', version);
  const action = useAction();
  function render(data: Catalog) {
    const props = { catalog: data, version, reload };
    switch (tab) {
      case 'overview': return <DashboardPanel version={version} owner={owner} />;
      case 'reservations': return <ReservationsPanel {...props} />;
      case 'calendar': return <CalendarPanel {...props} />;
      case 'queue': return <QueuePanel {...props} />;
      case 'customers': return <CustomersPanel {...props} />;
      case 'team': return <CatalogPanel key="team" {...props} mode="employees" />;
      case 'services': return <CatalogPanel key="services" {...props} mode="services" />;
      case 'finance': return <FinancePanel {...props} />;
      case 'reports': return <div className="flow"><h1>{t('reports')}</h1><Overview version={version} /></div>;
      case 'notifications': return <NotificationsPanel {...props} />;
      case 'settings': return <BusinessPanel {...props} />;
      case 'audit': return <AuditPanel version={version} />;
      case 'qr': return <QrPanel />;
    }
  }
  return <main id="main" className="container admin-page">
    <div className="admin-topbar">
      <button type="button" className="icon-button" aria-label={t('navigation')} aria-controls="admin-navigation"
        aria-expanded={!collapsed} onClick={() => setCollapsed(!collapsed)}><PanelLeft size={20} /></button>
      <div className="account-info"><strong>{catalog.data?.name ?? 'SmartBooking'}</strong>
      <small>{t(user.role)} · {user.email}</small></div>
      <button type="button" className="button secondary" disabled={action.busy}
        onClick={() => void action.act(() => api('/auth/logout', 'POST'), signOut)}><LogOut size={17} />{t('logout')}</button></div>
    <ErrorMessage code={action.error} />
    {catalog.data?.demo && <p className="demo">{t('demo')}</p>}
    <div className={'admin-grid' + (collapsed ? ' collapsed' : '')}>
      <nav className="admin-nav" id="admin-navigation" aria-label={t('dashboard')}>{tabs.filter((item) => !('owner' in item) || owner).map(({ id, label, icon: Icon }) =>
        <button key={id} type="button" title={t(label)} aria-label={t(label)} aria-current={id === tab ? 'page' : undefined}
          onClick={() => { setTab(id); if (matchMedia('(max-width: 900px)').matches) setCollapsed(true); }}>
          <Icon size={18} aria-hidden="true" /><span className="nav-text">{t(label)}</span></button>)}</nav>
      <div className="admin-content"><RemoteState remote={catalog}>{render}</RemoteState></div>
    </div>
  </main>;
}

export default function Admin() {
  const remote = useRemote<Session>('/auth/me');
  const [session, setSession] = useState<Session | null | undefined>();
  useEffect(() => {
    const expired = () => setSession(null);
    window.addEventListener('smartbooking:unauthorized', expired);
    return () => window.removeEventListener('smartbooking:unauthorized', expired);
  }, []);
  const user = session === undefined ? remote.data : session;
  if (session === undefined && remote.loading) return <main id="main" className="container narrow"><Loading /></main>;
  return user ? <Workspace user={user} signOut={() => setSession(null)} />
    : <Login signedIn={setSession} message={remote.error === 'sign_in_required' ? undefined : remote.error} />;
}
