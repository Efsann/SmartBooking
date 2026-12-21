import { useEffect, useState, type FormEvent } from 'react';
import { CalendarDays, Check, Clock3, Copy, ListOrdered, Ticket, Users } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, errorCode, query, useAction, useRemote } from './api';
import { QueueDisplay } from './CustomerSite';
import { useConfirm } from './feedback';
import { dateLabel, dayOffset, localDay, money, parseToken, serviceName, timeLabel } from './format';
import type { Catalog, QueueSummary, Receipt, Tracked } from './types';
import { ContactFields, Empty, ErrorMessage, Field, formData, Loading, RemoteState, Select, SlotChoices, StatusChip } from './ui';

export function QueueSnapshot({ link = false }: { link?: boolean }) {
  const { t } = useTranslation();
  const result = useRemote<QueueSummary>('/queue', 0, 15000);
  return <aside className="card snapshot" aria-labelledby="live-heading">
    <div className="card-title"><span className="tile-icon"><ListOrdered size={21} aria-hidden="true" /></span>
      <h2 id="live-heading">{t('live')}</h2></div>
    <RemoteState remote={result}>{(data) => <>
      <dl className="queue-stats">
        <div><dt><Users size={17} aria-hidden="true" />{t('waitingCount')}</dt><dd>{data.waiting}</dd></div>
        <div><dt><Ticket size={17} aria-hidden="true" />{t('servingCount')}</dt><dd>{data.serving}</dd></div>
        <div><dt><Clock3 size={17} aria-hidden="true" />{t('nextWait')}</dt>
          <dd>{data.estimated_minutes === null ? '—' : t('minutes', { count: data.estimated_minutes })}</dd></div>
      </dl>
      <p className="muted">{data.accepting ? t('queueNote') : t('queueClosed')}</p>
    </>}</RemoteState>
    {link && <a className="button secondary full" href="/queue">{t('queueLink')}</a>}
  </aside>;
}

export function Success({ receipt, walkIn }: { receipt: Receipt; walkIn: boolean }) {
  const { t, i18n } = useTranslation();
  const [copyState, setCopyState] = useState('');
  const url = new URL('/track', location.origin);
  url.hash = receipt.token;
  async function copy() {
    try { await navigator.clipboard.writeText(url.href); setCopyState('copied'); }
    catch { setCopyState('copy_failed'); }
  }
  return <section className="card flow" aria-live="polite">
    <div className="card-title"><span className="tile-icon"><Check size={22} aria-hidden="true" /></span>
      <h2>{t(walkIn ? 'ticketSaved' : 'appointmentSaved')}</h2></div>
    <p><StatusChip value={receipt.status} /></p>
    {receipt.code && <p className="ticket-code">{receipt.code}</p>}
    {receipt.starts_at && <p>{dateLabel(receipt.starts_at, i18n.language)} · {t('localTime')}</p>}
    {receipt.estimated_minutes !== undefined && <p>{t('nextWait')} · {t('minutes', { count: receipt.estimated_minutes })}</p>}
    <p className="muted">{t('saveLink')}</p>
    <Field label={t('trackingLink')}><input value={url.href} readOnly onFocus={(event) => event.target.select()} /></Field>
    <div className="actions"><a href={url.href} className="button primary">{t('track')}</a>
      <button className="button secondary" type="button" onClick={() => void copy()}><Copy size={16} aria-hidden="true" />{t('copyLink')}</button></div>
    {copyState && <p role="status">{t(copyState)}</p>}
  </section>;
}

export function VisitForm({ catalog, walkIn = false, admin = false, onSaved }:
  { catalog: Catalog; walkIn?: boolean; admin?: boolean; onSaved?: () => void }) {
  const { t, i18n } = useTranslation();
  const [service, setService] = useState('');
  const [employee, setEmployee] = useState('');
  const [day, setDay] = useState(localDay);
  const [slot, setSlot] = useState('');
  const [receipt, setReceipt] = useState<Receipt>();
  const action = useAction();
  const path = !walkIn && service && employee && day ? '/availability?' + query({ service_id: service, employee_id: employee, day }) : null;
  const availability = useRemote<{ slots: string[] }>(path);
  const selected = catalog.services.find((item) => item.id === service);
  const validSlot = availability.data?.slots.includes(slot) ?? false;
  function submit(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    const contact = { name: form.get('name'), phone: form.get('phone'), service_id: service };
    const body = walkIn ? contact : { ...contact, employee_id: employee, starts_at: slot };
    void action.act(async () => {
      try { return await api<Receipt>(walkIn ? '/queue' : admin ? '/admin/bookings' : '/bookings', 'POST', body); }
      catch (error) {
        if (errorCode(error) === 'slot_taken') { setSlot(''); availability.refresh(); }
        throw error;
      }
    }, (result) => { setReceipt(result); onSaved?.(); });
  }
  if (receipt) return <Success receipt={receipt} walkIn={walkIn} />;
  return <section className="card flow">
    <div className="card-title"><span className="tile-icon">{walkIn ? <Ticket size={22} /> : <CalendarDays size={22} />}</span>
      <h2>{t(admin ? 'newBooking' : walkIn ? 'queueTitle' : 'bookingTitle')}</h2></div>
    {!admin && <p className="muted">{t(walkIn ? 'queueBody' : 'bookingBody')}</p>}
    <form className="flow" onSubmit={submit}>
      <div className="form-grid">
        <Field label={t('service')}><Select required value={service} onChange={(event) => { setService(event.target.value); setEmployee(''); setSlot(''); }}>
          <option value="">{t('chooseService')}</option>
          {catalog.services.map((item) => <option key={item.id} value={item.id}>{serviceName(item, i18n.language)} · {money(item.price, i18n.language)}</option>)}
        </Select></Field>
        {!walkIn && <Field label={t('employee')}><Select required value={employee} onChange={(event) => { setEmployee(event.target.value); setSlot(''); }}>
          <option value="">{t('chooseEmployee')}</option>
          {catalog.employees.filter((item) => item.service_ids.includes(service)).map((item) =>
            <option key={item.id} value={item.id}>{item.name}</option>)}
        </Select></Field>}
      </div>
      {selected && <p className="muted inline"><Clock3 size={16} aria-hidden="true" />{t('minutes', { count: selected.duration })} · {money(selected.price, i18n.language)}</p>}
      {!catalog.services.length && <Empty label="noServices" />}
      {!walkIn && <>
        {!catalog.employees.length && <Empty label="noEmployees" />}
        <Field label={t('day')} hint={t('localTime')}><input type="date" required min={localDay()} max={dayOffset(localDay(), catalog.booking_days)}
          value={day} onChange={(event) => { setDay(event.target.value); setSlot(''); }} /></Field>
        <fieldset>
          <legend>{t('availableTimes')}</legend>
          {!path && <p className="muted">{t('chooseTime')}</p>}
          <RemoteState remote={availability}>{(data) => data.slots.length ? <div className="slots">
            {data.slots.map((start) => <label key={start} className="slot">
              <input type="radio" name="slot" value={start} checked={slot === start} onChange={() => setSlot(start)} required />
              <span>{timeLabel(start, i18n.language)}</span></label>)}
          </div> : <Empty label="noSlots" />}</RemoteState>
        </fieldset>
      </>}
      <ContactFields />
      <ErrorMessage code={action.error} />
      <button className="button primary" disabled={action.busy || !service || (!walkIn && !validSlot)} type="submit">
        {action.busy ? t('loading') : t(admin ? 'newBooking' : walkIn ? 'submitQueue' : 'submitBooking')}
      </button>
    </form>
  </section>;
}

export function PublicQueue() {
  const { t } = useTranslation();
  const catalog = useRemote<Catalog>('/catalog');
  return <main id="main" className="public-page container">
    <h1 className="page-title">{t('walkIn')}</h1>
    {catalog.data?.demo && <p className="demo">{t('demo')}</p>}
    <div className="public-grid">
      <RemoteState remote={catalog}>{(data) => <VisitForm catalog={data} walkIn />}</RemoteState>
      <QueueSnapshot />
    </div>
    <div className="site-section"><QueueDisplay /></div>
  </main>;
}

export function Tracking() {
  const { t, i18n } = useTranslation();
  const [token, setToken] = useState(() => parseToken(location.hash.slice(1)) ?? '');
  const [input, setInput] = useState(token);
  const [invalid, setInvalid] = useState(false);
  const [view, setView] = useState<{ token: string; result?: Tracked; error?: string }>();
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function update() {
      try {
        const result = await api<Tracked>('/track', 'POST', { token }, controller.signal);
        if (controller.signal.aborted) return;
        setView({ token, result });
        if (['pending', 'confirmed', 'waiting', 'called', 'serving'].includes(result.status)) timer = setTimeout(update, 15000);
      } catch (error) {
        if (!controller.signal.aborted) setView({ token, error: errorCode(error) });
      }
    }
    void update();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [token, attempt]);
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsed = parseToken(input);
    setInvalid(!parsed);
    if (!parsed) return;
    history.replaceState(null, '', '/track#' + parsed);
    setToken(parsed);
    setView(undefined);
    setAttempt((count) => count + 1);
  }
  const result = view?.token === token ? view.result : undefined;
  return <main id="main" className="container narrow">
    <section className="card flow">
      <div className="card-title"><span className="tile-icon"><Ticket size={22} aria-hidden="true" /></span><h1>{t('trackTitle')}</h1></div>
      <p className="muted">{t('trackBody')}</p>
      <form className="flow" onSubmit={submit}>
        <Field label={t('trackingInput')}><input required value={input} onChange={(event) => { setInput(event.target.value); setInvalid(false); }}
          autoComplete="off" spellCheck={false} maxLength={512} /></Field>
        <button type="submit" className="button primary">{t('checkStatus')}</button>
      </form>
      <ErrorMessage code={invalid ? 'invalid_tracking' : view?.token === token ? view.error : ''} />
      {token && view?.token !== token && <Loading />}
      {result && <div className="tracking-result flow" aria-live="polite">
        <div className="between"><h2>{t('bookingStatus')}</h2><StatusChip value={result.status} /></div>
        {result.code && <strong className="ticket-code">{result.code}</strong>}
        <p><strong>{serviceName(result, i18n.language)}</strong>{result.employee && <> · {result.employee}</>}</p>
        {result.starts_at && <p>{dateLabel(result.starts_at, i18n.language)} · {t('localTime')}</p>}
        {result.position != null && <p>{t('position')} · {result.position}</p>}
        {result.estimated_minutes != null && <p>{t('nextWait')} · {t('minutes', { count: result.estimated_minutes })}</p>}
      </div>}
      {result?.can_manage && <BookingControls key={token} token={token} booking={result}
        onChange={(updated) => setView({ token, result: updated })} />}
    </section>
  </main>;
}

function BookingControls({ token, booking, onChange }: {
  token: string; booking: Tracked; onChange: (updated: Tracked) => void;
}) {
  const { t } = useTranslation();
  const confirm = useConfirm();
  const [editing, setEditing] = useState(false);
  const [worker, setWorker] = useState(booking.employee_id ?? '');
  const [day, setDay] = useState(localDay);
  const [slot, setSlot] = useState('');
  const [slots, setSlots] = useState<string[]>();
  const [loading, setLoading] = useState(false);
  const [slotError, setSlotError] = useState('');
  const [revision, setRevision] = useState(0);
  const action = useAction();
  const catalog = useRemote<Catalog>(editing ? '/catalog' : null);
  useEffect(() => {
    if (!editing || !worker || !day) return;
    const controller = new AbortController();
    void api<{ slots: string[] }>('/track/availability', 'POST', { token, employee_id: worker, day }, controller.signal)
      .then((data) => { if (!controller.signal.aborted) { setSlots(data.slots); setLoading(false); } })
      .catch((err) => { if (!controller.signal.aborted) { setSlotError(errorCode(err)); setLoading(false); } });
    return () => controller.abort();
  }, [token, editing, worker, day, revision]);
  function resetSlots() { setSlots(undefined); setSlot(''); setSlotError(''); setLoading(true); }
  function changeTime(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void action.act(async () => {
      try {
        return await api<Tracked>('/track/reschedule', 'POST', { token, employee_id: worker, starts_at: slot });
      } catch (error) {
        if (errorCode(error) === 'slot_taken') { resetSlots(); setRevision((count) => count + 1); }
        throw error;
      }
    }, (updated) => { setEditing(false); onChange(updated); });
  }
  return <div className="flow">
    <div className="actions">
      <button type="button" className="button secondary" disabled={action.busy} onClick={() => {
        if (!editing) resetSlots(); setEditing(!editing); action.setError('');
      }}>{t(editing ? 'close' : 'reschedule')}</button>
      <button type="button" className="button secondary" disabled={action.busy} onClick={async () => {
        if (await confirm('removeConfirm')) void action.act(() => api<Tracked>('/track/cancel', 'POST', { token }), onChange, 'cancelled');
      }}>{t('cancelVisit')}</button>
    </div>
    <ErrorMessage code={action.error} />
    {editing && <RemoteState remote={catalog}>{(data) => <form className="flow" onSubmit={changeTime}>
      <Field label={t('employee')}><Select value={worker} onChange={(event) => {
        resetSlots(); setWorker(event.target.value);
      }} required>
        <option value="">{t('chooseEmployee')}</option>
        {data.employees.filter((item) => item.service_ids.includes(booking.service_id ?? ''))
          .map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </Select></Field>
      <Field label={t('day')} hint={t('localTime')}><input type="date" required value={day}
        min={localDay()} max={dayOffset(localDay(), data.booking_days)} onChange={(event) => {
          resetSlots(); setDay(event.target.value);
        }} /></Field>
      <ErrorMessage code={slotError} />
      {loading && worker && day && <Loading />}
      {slots && <SlotChoices values={slots} selected={slot} change={setSlot} />}
      <button className="button primary" disabled={action.busy || loading || !slots?.includes(slot)}>{t('save')}</button>
    </form>}</RemoteState>}
  </div>;
}
