import { useCallback, useState, type FormEvent } from 'react';
import type { DatesSetArg } from '@fullcalendar/core';
import FullCalendar from '@fullcalendar/react';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import luxonPlugin from '@fullcalendar/luxon3';
import azLocale from '@fullcalendar/core/locales/az';
import enGbLocale from '@fullcalendar/core/locales/en-gb';
import { CalendarPlus, RotateCw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, query, useAction, useRemote } from '../api';
import { calendarDay, dateLabel, dayOffset, localDay, money, parseQapik, serviceName, timeLabel, weekdayLabel, ZONE } from '../format';
import { useConfirm } from '../feedback';
import { QueueSnapshot, VisitForm } from '../Public';
import { QueueDisplay } from '../CustomerSite';
import type { Appointment, Catalog, QueueItem, Status } from '../types';
import { Empty, ErrorMessage, Field, formData, RemoteState, Select, StatusChip } from '../ui';

export type OperationsProps = { catalog: Catalog; version: number; reload: () => void };
const calendarPlugins = [dayGridPlugin, timeGridPlugin, luxonPlugin];
const calendarLocales = [azLocale, enGbLocale];

function Payment({ kind, id, price, reload, close }: { kind: 'appointment' | 'ticket'; id: string; price: number; reload: () => void; close: () => void }) {
  const { t } = useTranslation();
  const action = useAction();
  function submit(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    const amount = parseQapik(form.get('amount'));
    if (!amount) { action.setError('invalid_money'); return; }
    void action.act(() => api('/admin/payments/' + kind + '/' + id, 'POST', {
      amount, method: form.get('method'),
    }), () => { reload(); close(); }, 'paymentSaved');
  }
  return <form className="flow inline-form" onSubmit={submit}>
    <div className="form-grid"><Field label={t('amount')}><input name="amount" type="number" min="0.01" max="1000000" step="0.01"
      defaultValue={price ? (price / 100).toFixed(2) : undefined} required /></Field>
    <Field label={t('method')}><Select name="method" required>{['cash', 'card', 'other'].map((item) =>
      <option key={item} value={item}>{t(item)}</option>)}</Select></Field></div>
    <ErrorMessage code={action.error} />
    <div className="actions"><button className="button primary" disabled={action.busy}>{t('payment')}</button>
      <button className="button secondary" type="button" onClick={close}>{t('cancel')}</button></div>
  </form>;
}

export function BookingRow({ item, catalog, reload }: { item: Appointment; catalog: Catalog; reload: () => void }) {
  const { t, i18n } = useTranslation();
  const confirm = useConfirm();
  const action = useAction();
  const [editor, setEditor] = useState<'time' | 'payment'>();
  const pending = item.status === 'pending' || item.status === 'confirmed';
  const path = '/admin/bookings/' + item.id;
  async function status(next: Status) {
    if (next === 'cancelled' && !await confirm('removeConfirm')) return;
    void action.act(() => next === 'cancelled' ? api(path, 'DELETE') : api(path + '/status', 'PATCH', { status: next }), reload);
  }
  function reschedule(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    void action.act(() => api(path + '/time', 'PATCH', { employee_id: form.get('employee'), starts_at: form.get('starts') + ':00+04:00' }),
      () => { reload(); setEditor(undefined); });
  }
  return <article className="record" id={'visit-' + item.id} tabIndex={-1}>
    <div className="between"><strong>{item.kind === 'block' ? t('block') : serviceName(item, i18n.language)}</strong><StatusChip value={item.status} /></div>
    <p>{dateLabel(item.starts_at, i18n.language)} – {timeLabel(item.ends_at, i18n.language)} · {item.employee}</p>
    {item.customer && <p className="muted">{item.customer} · {money(item.price, i18n.language)}
      {item.paid !== null && <> · {t('paid')} {money(item.paid, i18n.language)}</>}</p>}
    {item.reason && <p className="muted">{item.reason}</p>}
    <div className="actions">
      {item.status === 'pending' && <button className="button secondary" disabled={action.busy} onClick={() => status('confirmed')}>{t('confirm')}</button>}
      {pending && <>
        <button className="button secondary" disabled={action.busy} onClick={() => setEditor(editor === 'time' ? undefined : 'time')}>{t('reschedule')}</button>
        {new Date(item.starts_at).valueOf() <= Date.now() && <button className="button secondary" disabled={action.busy} onClick={() => status('no_show')}>{t('markNoShow')}</button>}
        <button className="button secondary" disabled={action.busy} onClick={() => status('cancelled')}>{t('cancelVisit')}</button>
      </>}
      {item.status === 'serving' && <button className="button primary" disabled={action.busy} onClick={() => status('completed')}>{t('complete')}</button>}
      {item.status === 'completed' && item.paid === null &&
        <button className="button secondary" onClick={() => setEditor(editor === 'payment' ? undefined : 'payment')}>{t('payment')}</button>}
    </div>
    <ErrorMessage code={action.error} />
    {editor === 'time' && <form className="flow inline-form" onSubmit={reschedule}>
      <div className="form-grid"><Field label={t('employee')}><Select name="employee" defaultValue={item.employee_id} required>
        {catalog.employees.filter((worker) => !item.service_id || worker.service_ids.includes(item.service_id))
          .map((worker) => <option key={worker.id} value={worker.id}>{worker.name}</option>)}
      </Select></Field><Field label={t('dateTime')} hint={t('localTime')}><input type="datetime-local" name="starts" required
        min={localDay() + 'T00:00'} max={dayOffset(localDay(), catalog.booking_days) + 'T23:45'} step={900} /></Field></div>
      <div className="actions"><button className="button primary" disabled={action.busy}>{t('save')}</button>
        <button className="button secondary" type="button" onClick={() => setEditor(undefined)}>{t('cancel')}</button></div>
    </form>}
    {editor === 'payment' && <Payment kind="appointment" id={item.id} price={item.price} reload={reload} close={() => setEditor(undefined)} />}
  </article>;
}

function focusVisit(id: string) {
  const target = document.getElementById('visit-' + id);
  target?.focus({ preventScroll: true });
  target?.scrollIntoView({ block: 'center' });
}

export function CalendarPanel(props: OperationsProps) {
  const { t, i18n } = useTranslation();
  const [range, setRange] = useState({ start: localDay(), end: dayOffset(localDay(), 30) });
  const updateRange = useCallback(({ startStr, endStr }: DatesSetArg) => {
    const start = startStr.slice(0, 10);
    const end = dayOffset(endStr.slice(0, 10), -1);
    setRange((current) => current.start === start && current.end === end ? current : { start, end });
  }, []);
  const [creating, setCreating] = useState(false);
  const bookings = useRemote<Appointment[]>('/admin/bookings?' + query(range), props.version, 30000);
  const items = bookings.data ?? [];
  return <div className="flow">
    <div className="between"><h1>{t('calendar')}</h1>
      <button className="button primary" type="button" onClick={() => setCreating(!creating)}>
        <CalendarPlus size={18} aria-hidden="true" />{t(creating ? 'close' : 'newBooking')}</button></div>
    {creating && <VisitForm catalog={props.catalog} admin onSaved={props.reload} />}
    <section className="card calendar-card" aria-label={t('calendar')}>
      <p className="muted">{t('calendarHint')} · {t('localTime')}</p>
      <FullCalendar plugins={calendarPlugins} locales={calendarLocales}
        locale={i18n.language === 'az' ? 'az' : 'en-gb'} timeZone={ZONE} firstDay={1}
        initialView="dayGridMonth" height="auto" dayMaxEvents={2} allDaySlot={false}
        headerToolbar={{ start: 'prev,next today', center: 'title', end: 'dayGridMonth,timeGridWeek' }}
        buttonText={{ today: t('today'), month: t('month'), week: t('week') }}
        views={i18n.language === 'az' ? {
          dayGridMonth: { titleFormat: ({ date, start }) => {
            const { year, month } = start ?? date;
            return calendarDay([year, month + 1, 1].join('-'), 'az').split(' ').slice(1).join(' ');
          } },
          timeGridWeek: { titleFormat: ({ start, end, date }) => {
            const key = ({ year, month, day }: typeof date) => [year, month + 1, day].join('-');
            return calendarDay(key(start ?? date), 'az', false) + ' – ' + calendarDay(key(end ?? date), 'az');
          } },
        } : undefined}
        dayHeaderContent={i18n.language === 'az' ? ({ date, view }) => {
          const day = localDay(date);
          const weekday = (new Date(day + 'T12:00:00Z').getUTCDay() + 6) % 7;
          return weekdayLabel(weekday, 'az', true) + (view.type === 'timeGridWeek' ? ' ' + Number(day.slice(-2)) : '');
        } : undefined}
        moreLinkContent={({ num }) => t('moreEvents', { count: num })}
        eventTimeFormat={{ hour: '2-digit', minute: '2-digit', hour12: false }}
        datesSet={updateRange}
        events={items.map((item) => ({
          id: item.id, start: item.starts_at, end: item.ends_at, classNames: ['event-' + item.status],
          title: item.kind === 'block' ? t('block') + ' · ' + item.employee : serviceName(item, i18n.language) + ' · ' + item.employee,
        }))}
        eventClick={({ event }) => focusVisit(event.id)}
        eventDidMount={({ el, event }) => {
          el.tabIndex = 0;
          el.setAttribute('role', 'button');
          if (event.start) el.setAttribute('aria-label', dateLabel(event.start.toISOString(), i18n.language) + ' · ' + event.title);
          el.onkeydown = (key) => {
            if (key.key === 'Enter' || key.key === ' ') { key.preventDefault(); focusVisit(event.id); }
          };
        }} />
    </section>
    <section className="card flow"><div className="between"><h2>{t('visits')}</h2>
      <button className="icon-button" aria-label={t('refresh')} type="button" onClick={bookings.refresh}><RotateCw size={18} /></button></div>
      <RemoteState remote={bookings}>{(data) => data.length ? <div className="records">{data.map((item) =>
        <BookingRow key={item.id} item={item} catalog={props.catalog} reload={props.reload} />)}</div> : <Empty />}</RemoteState>
    </section>
  </div>;
}

function QueueRow({ item, reload }: { item: QueueItem; reload: () => void }) {
  const { t, i18n } = useTranslation();
  const confirm = useConfirm();
  const [pay, setPay] = useState(false);
  const action = useAction();
  async function status(next: string) {
    if (['cancelled', 'skipped'].includes(next) && !await confirm('removeConfirm')) return;
    void action.act(() => api('/admin/queue/' + item.id + '/status', 'PATCH', { status: next }), reload);
  }
  return <article className="record">
    <div className="between"><strong>{item.code}</strong><StatusChip value={item.status} /></div>
    <p>{item.customer} · {serviceName(item, i18n.language)}{item.employee && <> · {item.employee}</>}</p>
    <p className="muted">{money(item.price, i18n.language)}
      {item.paid !== null && <> · {t('paid')} {money(item.paid, i18n.language)}</>}</p>
    <div className="actions">
      {item.status === 'called' && <button className="button primary" disabled={action.busy} onClick={() => status('serving')}>{t('startService')}</button>}
      {['waiting', 'called'].includes(item.status) && <>
        <button className="button secondary" disabled={action.busy} onClick={() => status('cancelled')}>{t('cancelVisit')}</button>
        <button className="button secondary" disabled={action.busy} onClick={() => status('skipped')}>{t('skipTicket')}</button>
      </>}
      {item.status === 'serving' && <button className="button primary" disabled={action.busy} onClick={() => status('completed')}>{t('complete')}</button>}
      {item.status === 'completed' && item.paid === null && <button className="button secondary" onClick={() => setPay(!pay)}>{t('payment')}</button>}
    </div>
    <ErrorMessage code={action.error} />
    {pay && <Payment kind="ticket" id={item.id} price={item.price} reload={reload} close={() => setPay(false)} />}
  </article>;
}

export function QueuePanel(props: OperationsProps) {
  const { t } = useTranslation();
  const [employee, setEmployee] = useState('');
  const [day, setDay] = useState(localDay);
  const [feedback, setFeedback] = useState('');
  const action = useAction();
  const queue = useRemote<QueueItem[]>(day ? '/admin/queue?' + query({ day }) : null, props.version, 10000);
  const appointments = useRemote<Appointment[]>('/admin/bookings?' + query({ start: localDay(), end: localDay() }), props.version, 10000);
  function dispatch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const mode = (event.nativeEvent as SubmitEvent).submitter?.getAttribute('value') ?? 'start';
    setFeedback('');
    void action.act(() => api<{ status: string }>('/admin/queue/dispatch', 'POST', { employee_id: employee, mode }), (result) => {
      setFeedback(result.status === 'called' ? 'called' : 'started'); props.reload();
    });
  }
  return <div className="flow">
    <h1>{t('walkIn')}</h1>
    <div className="public-grid">
      <section className="card flow"><h2>{t('startNext')}</h2>
        <form className="flow" onSubmit={dispatch}>
          <Field label={t('employee')}><Select value={employee} onChange={(event) => setEmployee(event.target.value)} required>
            <option value="">{t('chooseEmployee')}</option>
            {props.catalog.employees.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </Select></Field>
          <p className="muted">{t('queueNote')}</p>
          <ErrorMessage code={action.error} />{feedback && <p className="notice" role="status">{t(feedback)}</p>}
          <div className="actions">
            <button className="button primary" value="call" disabled={!employee || action.busy}>{t('callNext')}</button>
            <button className="button secondary" value="start" disabled={!employee || action.busy}>{t('startNext')}</button>
          </div>
        </form>
      </section>
      <QueueSnapshot />
    </div>
    <QueueDisplay />
    <section className="card flow"><h2>{t('walkIn')}</h2><Field label={t('day')}><input type="date" required value={day} onChange={(event) => setDay(event.target.value)} /></Field>
      <RemoteState remote={queue}>{(data) => data.length ? <div className="records">{data.map((item) =>
        <QueueRow key={item.id} item={item} reload={props.reload} />)}</div> : <Empty />}</RemoteState>
    </section>
    <section className="card flow"><h2>{t('today')} · {t('visits')}</h2>
      <RemoteState remote={appointments}>{(data) => {
        const visits = data.filter((item) => item.kind === 'appointment');
        return visits.length ? <div className="records">{visits.map((item) => <BookingRow key={item.id} item={item}
          catalog={props.catalog} reload={props.reload} />)}</div> : <Empty />;
      }}</RemoteState>
    </section>
  </div>;
}
