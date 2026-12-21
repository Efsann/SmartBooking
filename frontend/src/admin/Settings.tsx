import { useState, type FormEvent } from 'react';
import { Plus, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, query, useAction, useRemote } from '../api';
import { dateLabel, dayOffset, localDay, money, parseQapik, profession, serviceName, timeInput, toMinutes, weekdayLabel } from '../format';
import { useConfirm } from '../feedback';
import type { Block, Catalog, Category, Customer, Employee, NamedService, Page, Service, Shift, Status } from '../types';
import { Empty, ErrorMessage, Field, formData, RemoteState, Select, StatusChip } from '../ui';

type Saved = { version: number; reload: () => void };

export function CatalogPanel({ mode, version, reload }: Saved & { mode: 'employees' | 'services' }) {
  const { t, i18n } = useTranslation();
  const confirm = useConfirm();
  const team = mode === 'employees';
  const base = '/admin/' + mode;
  const data = useRemote<(Employee | Service)[]>(base, version);
  const skills = useRemote<Service[]>(team ? '/admin/services' : null, version);
  const categories = useRemote<Category[]>(!team ? '/admin/categories' : null, version);
  const [edit, setEdit] = useState<Employee | Service | 'new'>();
  const [schedule, setSchedule] = useState<Employee>();
  const action = useAction();
  const worker = edit && edit !== 'new' && 'title' in edit ? edit : undefined;
  const service = edit && edit !== 'new' && 'name_en' in edit ? edit : undefined;
  function save(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    const current = edit && edit !== 'new' ? edit : undefined;
    const active = form.has('active');
    const price = parseQapik(form.get('price'));
    if (!team && price === null) { action.setError('invalid_money'); return; }
    const body = team ? { name: form.get('name'), title: form.get('title'), title_az: form.get('title_az'), active,
      bio_en: form.get('bio_en'), bio_az: form.get('bio_az'), service_ids: form.getAll('service_ids') } : {
      name_en: form.get('name_en'), name_az: form.get('name_az'), duration: Number(form.get('duration')),
      price, active, category_id: form.get('category_id') || null,
      description_en: form.get('description_en'), description_az: form.get('description_az'),
    };
    void action.act(() => api(current ? base + '/' + current.id : base, current ? 'PUT' : 'POST', body),
      () => { reload(); setEdit(undefined); });
  }
  async function archive(item: Employee | Service) {
    if (!await confirm('removeConfirm')) return;
    void action.act(() => api(base + '/' + item.id, 'DELETE'), reload);
  }
  return <div className="flow">
    <div className="between"><h1>{t(team ? 'employeesNav' : 'services')}</h1>
      <button className="button primary" type="button" onClick={() => { setEdit('new'); setSchedule(undefined); action.setError(''); }}>
        <Plus size={18} aria-hidden="true" />{t('add')}</button></div>
    <ErrorMessage code={action.error} />
    {edit && <form key={edit === 'new' ? 'new' : edit.id} className="card flow" onSubmit={save}>
      <h2>{t(edit === 'new' ? 'add' : 'edit')}</h2>
      {team ? <div className="form-grid">
        <Field label={t('name')}><input name="name" minLength={2} maxLength={100} required defaultValue={worker?.name} /></Field>
        <Field label={t('title')}><input name="title" maxLength={100} defaultValue={worker?.title} /></Field>
        <Field label={t('titleAz')}><input name="title_az" maxLength={100} defaultValue={worker?.title_az} /></Field>
        <Field label={t('descriptionEn')}><textarea name="bio_en" maxLength={650} defaultValue={worker?.bio_en} /></Field>
        <Field label={t('descriptionAz')}><textarea name="bio_az" maxLength={650} defaultValue={worker?.bio_az} /></Field>
      </div> : <div className="form-grid">
        <Field label={t('nameEn')}><input name="name_en" minLength={2} maxLength={100} required defaultValue={service?.name_en} /></Field>
        <Field label={t('nameAz')}><input name="name_az" minLength={2} maxLength={100} required defaultValue={service?.name_az} /></Field>
        <Field label={t('duration')}><input name="duration" type="number" min={5} max={480} required defaultValue={service?.duration ?? 30} /></Field>
        <Field label={t('price')}><input name="price" type="number" min={0} max={1000000} step="0.01" required defaultValue={service ? service.price / 100 : undefined} /></Field>
        <Field label={t('descriptionEn')}><textarea name="description_en" maxLength={900} defaultValue={service?.description_en} /></Field>
        <Field label={t('descriptionAz')}><textarea name="description_az" maxLength={900} defaultValue={service?.description_az} /></Field>
        <RemoteState remote={categories}>{(items) => <Field label={t('category')}><Select name="category_id" defaultValue={service?.category_id ?? ''}>
          <option value="">{t('uncategorized')}</option>
          {items.map((item) => <option value={item.id} key={item.id}>{serviceName(item, i18n.language)}</option>)}
        </Select></Field>}</RemoteState>
      </div>}
      {team && <fieldset><legend>{t('specialties')}</legend><RemoteState remote={skills}>{(items) =>
        items.length ? <div className="skill-checks">{items.map((item) => <label key={item.id} className="inline">
          <input type="checkbox" name="service_ids" value={item.id} defaultChecked={worker?.service_ids.includes(item.id)} />
          {serviceName(item, i18n.language)}{!item.active && <small>({t('inactive')})</small>}
        </label>)}</div> : <Empty label="noServices" />
      }</RemoteState></fieldset>}
      <label className="inline"><input type="checkbox" name="active" defaultChecked={worker?.active ?? service?.active ?? true} />{t('active')}</label>
      <div className="actions"><button className="button primary" disabled={action.busy || (team ? !skills.data : !categories.data)}>{t('save')}</button>
        <button className="button secondary" type="button" onClick={() => setEdit(undefined)}>{t('cancel')}</button></div>
    </form>}
    {worker && <EmployeePhotoEditor key={worker.id} worker={worker} reload={reload} />}
    {schedule && <Schedule key={schedule.id} employee={schedule} version={version} reload={reload} close={() => setSchedule(undefined)} />}
    <section className="card flow"><h2>{t(team ? 'roster' : 'catalog')}</h2>
      <RemoteState remote={data}>{(items) => items.length ? <div className="records">{items.map((item) =>
        <article key={item.id} className="record">
          <div className="between"><strong>{'title' in item ? item.name : serviceName(item, i18n.language)}</strong>
            <StatusChip value={item.active ? 'active' : 'inactive'} /></div>
          <p className="muted">{'title' in item ? profession(item.title, item.title_az, i18n.language) : <>
            <span className="money">{money(item.price, i18n.language)}</span> · {t('minutes', { count: item.duration })}</>}</p>
          <div className="actions">
            <button className="button secondary" type="button" onClick={() => { setEdit(item); setSchedule(undefined); action.setError(''); }}>{t('edit')}</button>
            {'title' in item && <button className="button secondary" type="button" onClick={() => { setSchedule(item); setEdit(undefined); }}>{t('schedules')}</button>}
            {item.active && <button className="button secondary" type="button" disabled={action.busy} onClick={() => archive(item)}>{t('archive')}</button>}
          </div>
        </article>)}</div> : <Empty />}</RemoteState>
    </section>
    {!team && <RemoteState remote={categories}>{(items) => <CategoryEditor items={items} reload={reload} />}</RemoteState>}
  </div>;
}

function EmployeePhotoEditor({ worker, reload }: { worker: Employee; reload: () => void }) {
  const { t } = useTranslation();
  const confirm = useConfirm();
  const action = useAction();
  const [present, setPresent] = useState(worker.has_photo);
  const route = '/admin/employees/' + worker.id + '/photo';
  function submit(event: FormEvent<HTMLFormElement>) {
    const element = event.currentTarget;
    const photo = formData(event).get('photo');
    if (!(photo instanceof File) || !photo.size) { action.setError('photo_invalid'); return; }
    if (photo.size > 200 * 1024) { action.setError('photo_too_large'); return; }
    void action.act(() => api(route, 'PUT', photo), () => { setPresent(true); element.reset(); reload(); }, 'saved');
  }
  return <form className="card flow" onSubmit={submit}>
    <Field label={t('photo')} hint={t('photoHint')}><input name="photo" type="file" accept="image/jpeg,image/png,image/webp" required /></Field>
    <ErrorMessage code={action.error} />
    <div className="actions"><button className="button secondary" disabled={action.busy}>{t('save')}</button>
      {present && <button type="button" className="button secondary" disabled={action.busy} onClick={async () => {
        if (await confirm('removeConfirm')) void action.act(() => api(route, 'DELETE'), () => { setPresent(false); reload(); }, 'saved');
      }}>{t('removePhoto')}</button>}</div>
  </form>;
}

function CategoryEditor({ items, reload }: { items: Category[]; reload: () => void }) {
  const { t, i18n } = useTranslation();
  const [editing, setEditing] = useState<Category | 'new'>();
  const action = useAction();
  const record = editing && editing !== 'new' ? editing : undefined;
  function save(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    void action.act(() => api(record ? '/admin/categories/' + record.id : '/admin/categories', record ? 'PUT' : 'POST', {
      name_en: form.get('name_en'), name_az: form.get('name_az'),
    }), () => { setEditing(undefined); reload(); });
  }
  return <section className="card flow">
    <div className="between"><h2>{t('categories')}</h2><button className="button secondary" type="button"
      onClick={() => setEditing('new')}>{t('add')}</button></div>
    {editing && <form key={record?.id ?? 'new'} className="flow" onSubmit={save}>
      <div className="form-grid">
        <Field label={t('nameEn')}><input name="name_en" required minLength={2} maxLength={100} defaultValue={record?.name_en} /></Field>
        <Field label={t('nameAz')}><input name="name_az" required minLength={2} maxLength={100} defaultValue={record?.name_az} /></Field>
      </div><div className="actions"><button className="button primary" disabled={action.busy}>{t('save')}</button>
        <button type="button" className="button secondary" onClick={() => setEditing(undefined)}>{t('cancel')}</button></div>
    </form>}
    <ErrorMessage code={action.error} />
    {items.length ? <ul className="capacity-list">{items.map((item) => <li key={item.id}>
      {serviceName(item, i18n.language)}
      <div className="actions"><button type="button" className="button secondary" onClick={() => setEditing(item)}>{t('edit')}</button>
        <button type="button" className="button secondary" disabled={action.busy} onClick={() => {
          if (window.confirm(t('removeConfirm'))) void action.act(() => api('/admin/categories/' + item.id, 'DELETE'), reload);
        }}>{t('delete')}</button></div>
    </li>)}</ul> : <Empty />}
  </section>;
}

function Schedule({ employee, version, reload, close }: Saved & { employee: Employee; close: () => void }) {
  const { t } = useTranslation();
  const path = '/admin/employees/' + employee.id + '/schedule';
  const data = useRemote<Shift[]>(path, version);
  return <section className="card flow">
    <div className="between"><h2>{t('schedules')} · {employee.name}</h2>
      <button type="button" className="icon-button" aria-label={t('close')} onClick={close}><X size={20} /></button></div>
    <RemoteState remote={data}>{(shifts) => <ShiftForm initial={shifts} save={(items) => api(path, 'PUT', { shifts: items })}
      saved={() => { reload(); close(); }} />}</RemoteState>
  </section>;
}

type ShiftDraft = { id: number; weekday: number; start: string; end: string };

export function ShiftForm({ initial, save, saved }: { initial: Shift[]; save: (items: Shift[]) => Promise<unknown>; saved: () => void }) {
  const { t, i18n } = useTranslation();
  const [shifts, setShifts] = useState<ShiftDraft[]>(() => initial.map((shift, id) =>
    ({ id, weekday: shift.weekday, start: timeInput(shift.starts), end: timeInput(shift.ends) })));
  const [nextId, setNextId] = useState(initial.length);
  const action = useAction();
  const days = Array.from({ length: 7 }, (_, weekday) => weekdayLabel(weekday, i18n.language));
  function update(index: number, change: Partial<ShiftDraft>) {
    setShifts((items) => items.map((item) => item.id === index ? { ...item, ...change } : item));
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const rows: Shift[] = [];
    for (const item of shifts) {
      const starts = toMinutes(item.start);
      const ends = toMinutes(item.end);
      if (starts === null || ends === null || starts >= ends) { action.setError('validTime'); return; }
      rows.push({ weekday: item.weekday, starts, ends });
    }
    void action.act(() => save(rows), saved);
  }
  return <form className="flow" onSubmit={submit}>
    <p className="muted">{t('scheduleNote')} · {t('localTime')}</p>
    {!shifts.length && <Empty label="noShifts" />}
    {shifts.map((shift) => <div key={shift.id} className="shift-row">
      <Field label={t('weekday')}><Select value={shift.weekday} onChange={(event) => update(shift.id, { weekday: +event.target.value })}>
        {days.map((day, index) => <option key={day} value={index}>{day}</option>)}</Select></Field>
      <Field label={t('start')}><input value={shift.start} onChange={(event) => update(shift.id, { start: event.target.value })} placeholder="09:00" required /></Field>
      <Field label={t('end')}><input value={shift.end} onChange={(event) => update(shift.id, { end: event.target.value })} placeholder="18:00" required /></Field>
      <button className="icon-button" type="button" aria-label={t('removeShift')}
        onClick={() => setShifts((items) => items.filter((item) => item.id !== shift.id))}><X size={19} /></button>
    </div>)}
    <ErrorMessage code={action.error} />
    <div className="actions">
      <button className="button secondary" type="button" disabled={shifts.length >= 42} onClick={() => {
        setShifts([...shifts, { id: nextId, weekday: 0, start: '09:00', end: '18:00' }]); setNextId(nextId + 1);
      }}><Plus size={17} />{t('addShift')}</button>
      <button className="button primary" disabled={action.busy}>{t('save')}</button>
    </div>
  </form>;
}

export function BlocksPanel({ catalog, version, reload }: Saved & { catalog: Catalog }) {
  const { t, i18n } = useTranslation();
  const [wholeDay, setWholeDay] = useState(false);
  const data = useRemote<Block[]>('/admin/blocks', version);
  const action = useAction();
  function submit(event: FormEvent<HTMLFormElement>) {
    const element = event.currentTarget;
    const form = formData(event);
    const start = String(form.get('start'));
    const end = String(form.get('end'));
    void action.act(() => api('/admin/blocks', 'POST', { employee_id: form.get('employee'),
      starts_at: wholeDay ? start + 'T00:00:00+04:00' : start + ':00+04:00',
      ends_at: wholeDay ? dayOffset(end, 1) + 'T00:00:00+04:00' : end + ':00+04:00', reason: form.get('reason'),
    }), () => { element.reset(); reload(); });
  }
  return <div className="flow"><h1>{t('blocks')}</h1>
    <form className="card flow" onSubmit={submit}><h2>{t('newBlock')}</h2>
      <div className="form-grid"><Field label={t('employee')}><Select name="employee" required>
        <option value="">{t('chooseEmployee')}</option>{catalog.employees.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
      </Select></Field><Field label={t('reason')}><input name="reason" maxLength={160} /></Field></div>
      <label className="inline"><input type="checkbox" checked={wholeDay} onChange={(event) => setWholeDay(event.target.checked)} />{t('allDay')}</label>
      <div className="form-grid"><Field label={t('start')} hint={t('localTime')}><input key={'start' + wholeDay} name="start" type={wholeDay ? 'date' : 'datetime-local'} required /></Field>
        <Field label={t('end')} hint={t('localTime')}><input key={'end' + wholeDay} name="end" type={wholeDay ? 'date' : 'datetime-local'} required /></Field></div>
      <ErrorMessage code={action.error} /><button className="button primary" disabled={action.busy || !catalog.employees.length}>{t('newBlock')}</button>
    </form>
    <section className="card flow"><h2>{t('blocks')}</h2>
      <RemoteState remote={data}>{(items) => items.length ? <div className="records">{items.map((item) => <article className="record" key={item.id}>
        <div className="between"><strong>{item.employee}</strong><StatusChip value="blocked" /></div>
        <p>{dateLabel(item.starts_at, i18n.language)} – {dateLabel(item.ends_at, i18n.language)}</p>
        {item.reason && <p className="muted">{item.reason}</p>}
        <button type="button" className="button secondary" disabled={action.busy} onClick={() => {
          if (window.confirm(t('removeConfirm'))) void action.act(() => api('/admin/blocks/' + item.id, 'DELETE'), reload);
        }}>{t('delete')}</button>
      </article>)}</div> : <Empty />}</RemoteState>
    </section></div>;
}

export function PageButtons({ offset, onChange, more }: { offset: number; onChange: (value: number) => void; more: boolean }) {
  const { t } = useTranslation();
  return <div className="actions">
    <button type="button" className="button secondary" disabled={!offset} onClick={() => onChange(offset - 50)}>{t('previous')}</button>
    <button type="button" className="button secondary" disabled={!more} onClick={() => onChange(offset + 50)}>{t('next')}</button>
  </div>;
}

export function CustomersPanel({ version, reload }: Saved) {
  const { t } = useTranslation();
  const [search, setSearch] = useState('');
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState<Customer | 'new'>();
  const [history, setHistory] = useState<Customer>();
  const result = useRemote<Page<Customer>>('/admin/customers?' + query({ query: search, offset }), version);
  const action = useAction();
  const item = editing && editing !== 'new' ? editing : undefined;
  function submit(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    void action.act(() => api(item ? '/admin/customers/' + item.id : '/admin/customers', item ? 'PUT' : 'POST',
      { name: form.get('name'), phone: form.get('phone'), notes: form.get('notes') }),
    () => { setEditing(undefined); reload(); });
  }
  return <div className="flow"><div className="between"><h1>{t('customers')}</h1>
    <button type="button" className="button primary" onClick={() => { setEditing('new'); action.setError(''); }}><Plus size={18} />{t('add')}</button></div>
    {editing && <form className="card flow" key={item?.id ?? 'new'} onSubmit={submit}>
      <h2>{t(item ? 'edit' : 'add')}</h2><div className="form-grid">
        <Field label={t('name')}><input name="name" required minLength={2} maxLength={100} defaultValue={item?.name} /></Field>
        <Field label={t('phone')}><input type="tel" name="phone" required minLength={7} maxLength={24} defaultValue={item?.phone} /></Field>
      </div><Field label={t('notes')}><textarea name="notes" maxLength={1000} rows={3} defaultValue={item?.notes} /></Field>
      <ErrorMessage code={action.error} /><div className="actions"><button className="button primary" disabled={action.busy}>{t('save')}</button>
        <button className="button secondary" type="button" onClick={() => setEditing(undefined)}>{t('cancel')}</button></div>
    </form>}
    {history && <CustomerHistory key={history.id} person={history} version={version} close={() => setHistory(undefined)} />}
    <section className="card flow">
      <form className="actions" onSubmit={(event) => { const form = formData(event); setOffset(0); setSearch(String(form.get('search')).trim()); }}>
        <Field label={t('searchCustomers')}><input type="search" name="search" maxLength={100} /></Field>
        <button className="button secondary">{t('search')}</button>
      </form>
      <RemoteState remote={result}>{(data) => <>
        {!data.items.length ? <Empty /> : <div className="table-scroll"><table><thead><tr>
          {[t('name'), t('phone'), t('notes'), t('actions')].map((label) => <th key={label} scope="col">{label}</th>)}
        </tr></thead><tbody>{data.items.map((customer) => <tr key={customer.id}><td>{customer.name}</td>
          <td>{customer.phone}</td><td>{customer.notes || '—'}</td><td>
            <div className="actions">
              <button type="button" className="button secondary" onClick={() => { setEditing(customer); action.setError(''); }}>{t('edit')}</button>
              <button type="button" className="button secondary" onClick={() => { setHistory(customer); setEditing(undefined); }}>{t('history')}</button>
            </div>
          </td></tr>)}</tbody></table></div>}
        <PageButtons offset={offset} onChange={setOffset} more={data.has_more} />
      </>}</RemoteState>
    </section>
  </div>;
}

type CustomerVisit = NamedService & { kind: string; id: string; happened_at: string; status: Status;
  paid: number | null; method: string | null; paid_at: string | null };

function CustomerHistory({ person, version, close }: { person: Customer; version: number; close: () => void }) {
  const { t, i18n } = useTranslation();
  const [offset, setOffset] = useState(0);
  const history = useRemote<Page<CustomerVisit>>('/admin/customers/' + person.id + '/history?' + query({ offset }), version);
  return <section className="card flow">
    <div className="between"><h2>{t('history')} · {person.name}</h2>
      <button type="button" className="button secondary" onClick={close}>{t('close')}</button>
    </div>
    <RemoteState remote={history}>{(page) => <>
      {page.items.length ? <div className="records">{page.items.map((visit) => <article className="record" key={visit.kind + visit.id}>
        <div className="between"><strong>{serviceName(visit, i18n.language)}</strong><StatusChip value={visit.status} /></div>
        <p>{t(visit.kind)} · {dateLabel(visit.happened_at, i18n.language)}</p>
        {visit.paid !== null && visit.paid_at && <p>{t('paid')} {money(visit.paid, i18n.language)} · {t(visit.method ?? 'other')}
          <br />{dateLabel(visit.paid_at, i18n.language)}</p>}
      </article>)}</div> : <Empty />}
      <PageButtons offset={offset} onChange={setOffset} more={page.has_more} />
    </>}</RemoteState>
  </section>;
}
