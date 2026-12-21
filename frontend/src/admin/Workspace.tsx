import { useState, type FormEvent } from 'react';
import { CalendarPlus, ChartNoAxesCombined, CircleCheck, CircleX, Clock3, Wallet } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, query, useAction, useRemote } from '../api';
import { dateLabel, dayOffset, localDay, money, serviceName } from '../format';
import type { Appointment, Capacity, NamedService, Page, Profile, Status } from '../types';
import { Empty, ErrorMessage, Field, formData, RemoteState, Select, StatusChip } from '../ui';
import { VisitForm } from '../Public';
import { BlocksPanel, PageButtons, ShiftForm } from './Settings';
import { BookingRow, type OperationsProps } from './Visits';
import { DashboardInsights } from './DashboardInsights';

type Upcoming = NamedService & { id: string; starts_at: string; status: Status; employee: string; customer: string };
type DashboardStats = { actual?: number; projected?: number; week_actual?: number; month_actual?: number; completed: number; cancelled: number;
  waiting: number; upcoming_total: number; upcoming: Upcoming[]; employees: Capacity[] };

export function DashboardPanel({ version, owner }: { version: number; owner: boolean }) {
  const { t, i18n } = useTranslation();
  const remote = useRemote<DashboardStats>('/admin/dashboard', version, 15000);
  const currency = (value?: number) => value === undefined ? undefined : money(value, i18n.language);
  return <div className="flow"><h1>{t('dashboardNav')}</h1>
    <RemoteState remote={remote}>{(data) => <div className="flow">
      <div className="metrics metrics-v11">
        {([{ label: 'todayRevenue', value: currency(data.actual), icon: Wallet },
          { label: 'weekRevenue', value: currency(data.week_actual), icon: Wallet },
          { label: 'monthRevenue', value: currency(data.month_actual), icon: Wallet },
          { label: 'todayProjected', value: currency(data.projected), icon: ChartNoAxesCombined },
          { label: 'completedToday', value: data.completed, icon: CircleCheck },
          { label: 'cancelledToday', value: data.cancelled, icon: CircleX },
          { label: 'waitingCount', value: data.waiting, icon: Clock3 },
          { label: 'upcoming', value: data.upcoming_total, icon: CalendarPlus },
          { label: 'available', value: data.employees.filter((employee) => employee.status === 'available').length, icon: CircleCheck },
          { label: 'busy', value: data.employees.filter((employee) => employee.status === 'busy').length, icon: Clock3 }]).filter((item) => item.value !== undefined)
          .map(({ label, value, icon: Icon }) => <article className="card metric" key={label}>
            <span className="tile-icon"><Icon size={19} aria-hidden="true" /></span>
            <h2>{t(label)}</h2><strong className={typeof value === 'string' ? 'money' : undefined}>{value}</strong>
          </article>)}
      </div>
      <div className="admin-columns">
        <section className="card flow"><h2>{t('upcoming')}</h2>
          {data.upcoming.length ? <ul className="flow">{data.upcoming.map((visit) => <li className="record" key={visit.id}>
            <div className="between"><strong>{serviceName(visit, i18n.language)}</strong><StatusChip value={visit.status} /></div>
            <p>{dateLabel(visit.starts_at, i18n.language)} · {visit.employee}</p><p className="muted">{visit.customer}</p>
          </li>)}</ul> : <Empty />}
        </section>
        <section className="card flow"><h2>{t('capacity')}</h2>
          {data.employees.length ? <ul className="capacity-list">{data.employees.map((worker) =>
            <li key={worker.id}>{worker.name}<StatusChip value={worker.status} /></li>)}</ul> : <Empty label="noEmployees" />}
        </section>
      </div>
    </div>}</RemoteState>
    {owner && <DashboardInsights version={version} />}
  </div>;
}

export function ReservationsPanel(props: OperationsProps) {
  const { t } = useTranslation();
  const [filters, setFilters] = useState({ start: dayOffset(localDay(), -7), end: dayOffset(localDay(), 30), query: '', status: '', employee_id: '' });
  const [offset, setOffset] = useState(0);
  const [creating, setCreating] = useState(false);
  const route = '/admin/reservations?' + query(Object.fromEntries(
    Object.entries({ ...filters, offset }).filter(([, value]) => value !== ''),
  ));
  const remote = useRemote<Page<Appointment>>(route, props.version, 20000);
  function filter(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    setFilters({ start: String(form.get('start')), end: String(form.get('end')), query: String(form.get('query')),
      status: String(form.get('status')), employee_id: String(form.get('employee_id')) });
    setOffset(0);
  }
  return <div className="flow"><div className="between"><h1>{t('reservationsNav')}</h1>
    <button type="button" className="button primary" onClick={() => setCreating(!creating)}>
      <CalendarPlus size={17} aria-hidden="true" />{t(creating ? 'close' : 'newBooking')}</button></div>
    {creating && <VisitForm catalog={props.catalog} admin onSaved={props.reload} />}
    <section className="card flow">
      <form className="admin-filters" onSubmit={filter}>
        <Field label={t('from')}><input type="date" name="start" defaultValue={filters.start} required /></Field>
        <Field label={t('to')}><input type="date" name="end" defaultValue={filters.end} required /></Field>
        <Field label={t('findReservations')}><input type="search" name="query" maxLength={100} defaultValue={filters.query} /></Field>
        <Field label={t('bookingStatus')}><Select name="status" defaultValue={filters.status}>
          <option value="">{t('all')}</option>
          {['pending', 'confirmed', 'serving', 'completed', 'cancelled', 'no_show'].map((status) =>
            <option key={status} value={status}>{t(status)}</option>)}
        </Select></Field>
        <Field label={t('employee')}><Select name="employee_id" defaultValue={filters.employee_id}>
          <option value="">{t('all')}</option>
          {props.catalog.employees.map((worker) => <option key={worker.id} value={worker.id}>{worker.name}</option>)}
        </Select></Field>
        <button className="button secondary">{t('search')}</button>
      </form>
      <RemoteState remote={remote}>{(data) => <>
        {data.items.length ? <div className="records">{data.items.map((item) =>
          <BookingRow key={item.id} item={item} catalog={props.catalog} reload={props.reload} />)}</div> : <Empty />}
        <PageButtons offset={offset} onChange={setOffset} more={data.has_more} />
      </>}</RemoteState>
    </section>
  </div>;
}

function ProfileEditor({ profile, reload }: { profile: Profile; reload: () => void }) {
  const { t } = useTranslation();
  const action = useAction();
  const [saved, setSaved] = useState(false);
  function save(event: FormEvent<HTMLFormElement>) {
    const fields = Object.fromEntries(formData(event));
    setSaved(false);
    void action.act(() => api('/admin/profile', 'PUT', { ...profile, ...fields,
      website: fields.website || null, social_url: fields.social_url || null,
    }), () => { setSaved(true); reload(); });
  }
  return <div className="flow">
    <form className="card flow" onSubmit={save}>
      <h2>{t('contact')}</h2>
      <div className="form-grid">
        <Field label={t('name')}><input name="name" required minLength={2} maxLength={100} defaultValue={profile.name} /></Field>
        <Field label={t('address')}><input name="address" maxLength={240} defaultValue={profile.address} /></Field>
        <Field label={t('phone')} hint={t('phoneHint')}><input name="phone" type="tel" defaultValue={profile.phone} maxLength={16} /></Field>
        <Field label={t('website')}><input name="website" type="url" defaultValue={profile.website} /></Field>
        <Field label={t('social')}><input name="social_url" type="url" defaultValue={profile.social_url} /></Field>
        <Field label={t('descriptionEn')}><textarea name="description_en" maxLength={1200} defaultValue={profile.description_en} /></Field>
        <Field label={t('descriptionAz')}><textarea name="description_az" maxLength={1200} defaultValue={profile.description_az} /></Field>
      </div>
      <ErrorMessage code={action.error} />{saved && <p role="status" className="notice">{t('saved')}</p>}
      <button className="button primary" disabled={action.busy}>{t('save')}</button>
    </form>
    <section className="card flow"><h2>{t('hours')}</h2>
      <ShiftForm initial={profile.opening_hours} save={(opening_hours) => api('/admin/profile', 'PUT', {
        ...profile, opening_hours, website: profile.website || null, social_url: profile.social_url || null,
      })} saved={() => { setSaved(true); reload(); }} />
    </section>
  </div>;
}

type Account = { id: string; email: string; role: 'staff'; active: boolean };

function AccountsPanel({ version, reload }: Pick<OperationsProps, 'version' | 'reload'>) {
  const { t } = useTranslation();
  const [editing, setEditing] = useState<Account | 'new'>();
  const [offset, setOffset] = useState(0);
  const data = useRemote<Page<Account>>('/admin/accounts?' + query({ offset }), version);
  const action = useAction();
  const account = editing && editing !== 'new' ? editing : undefined;
  function save(event: FormEvent<HTMLFormElement>) {
    const data = formData(event);
    const body = { email: data.get('email'), password: data.get('password') || null };
    void action.act(() => account ? api('/admin/accounts/' + account.id, 'PATCH', { ...body, active: data.has('active') })
      : api('/admin/accounts', 'POST', body), () => { setEditing(undefined); reload(); });
  }
  return <section className="card flow"><div className="between"><h2>{t('accounts')}</h2>
    <button className="button secondary" type="button" onClick={() => setEditing('new')}>{t('add')}</button></div>
    {editing && <form key={account?.id ?? 'new'} className="flow" onSubmit={save}>
      <div className="form-grid"><Field label={t('email')}>
        <input name="email" type="email" maxLength={254} required defaultValue={account?.email} />
      </Field><Field label={t('password')} hint={account ? t('retainPassword') : undefined}>
        <input name="password" type="password" autoComplete="new-password" minLength={12} maxLength={256} required={!account} />
      </Field></div>
      {account && <label className="inline"><input type="checkbox" name="active" defaultChecked={account.active} />{t('activeAccount')}</label>}
      <div className="actions"><button className="button primary" disabled={action.busy}>{t('save')}</button>
        <button className="button secondary" type="button" onClick={() => setEditing(undefined)}>{t('cancel')}</button></div>
    </form>}
    <ErrorMessage code={action.error} />
    <RemoteState remote={data}>{(page) => <>
      {page.items.length ? <ul className="capacity-list">{page.items.map((item) => <li key={item.id}>
        <div><strong>{item.email}</strong><p><StatusChip value={item.active ? 'active' : 'inactive'} /></p></div>
        <button type="button" className="button secondary" onClick={() => setEditing(item)}>{t('edit')}</button>
      </li>)}</ul> : <Empty />}
      <PageButtons offset={offset} onChange={setOffset} more={page.has_more} />
    </>}</RemoteState>
  </section>;
}

export function BusinessPanel(props: OperationsProps) {
  const { t } = useTranslation();
  const profile = useRemote<Profile>('/admin/profile', props.version);
  return <div className="flow"><h1>{t('settings')}</h1>
    <RemoteState remote={profile}>{(data) => <ProfileEditor profile={data} reload={props.reload} />}</RemoteState>
    <AccountsPanel {...props} />
    <details className="card flow"><summary>{t('blocks')}</summary><BlocksPanel {...props} /></details>
  </div>;
}

type NotificationPage = Page<{ id: string; kind: string; status: string; created_at: string }> & {
  notify_bookings: boolean; notify_queue: boolean; configured: boolean;
};

export function NotificationsPanel({ version, reload }: Pick<OperationsProps, 'version' | 'reload'>) {
  const { t, i18n } = useTranslation();
  const [offset, setOffset] = useState(0);
  const action = useAction();
  const data = useRemote<NotificationPage>('/admin/notifications?' + query({ offset }), version, 20000);
  function save(event: FormEvent<HTMLFormElement>) {
    const fields = formData(event);
    void action.act(() => api('/admin/notifications', 'PUT',
      { notify_bookings: fields.has('bookings'), notify_queue: fields.has('queue') }), reload);
  }
  return <div className="flow"><h1>{t('notifications')}</h1><RemoteState remote={data}>{(page) => <>
    <form className="card flow" onSubmit={save} key={String(page.notify_bookings) + page.notify_queue}>
      <p>{t(page.configured ? 'notificationsConnected' : 'notificationsDisabled')}</p>
      <label className="inline"><input name="bookings" type="checkbox" defaultChecked={page.notify_bookings} />{t('notifyBookings')}</label>
      <label className="inline"><input name="queue" type="checkbox" defaultChecked={page.notify_queue} />{t('notifyQueue')}</label>
      <ErrorMessage code={action.error} /><button className="button primary" disabled={action.busy}>{t('save')}</button>
    </form>
    <section className="card flow">
      {page.items.length ? <ul className="capacity-list">{page.items.map((item) => <li key={item.id}>
        <div>{t(item.kind)}<small className="block">{dateLabel(item.created_at, i18n.language)}</small></div>
        <StatusChip value={item.status} />
      </li>)}</ul> : <Empty />}
      <PageButtons offset={offset} onChange={setOffset} more={page.has_more} />
    </section>
  </>}</RemoteState></div>;
}
