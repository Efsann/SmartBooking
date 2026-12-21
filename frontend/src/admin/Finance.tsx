import { useState, type FormEvent } from 'react';
import { Download, Plus } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, query, useAction, useRemote } from '../api';
import { calendarDay, dayOffset, localDay, money, parseQapik, serviceName } from '../format';
import type { NamedService, Page } from '../types';
import { Empty, ErrorMessage, Field, formData, RemoteState, Select } from '../ui';
import { PageButtons } from './Settings';

type Period = 'day' | 'week' | 'month';
type PeriodTotals = { day: string; actual: number; projected: number; expenses: number; net: number; bookings: number; cancelled: number };
type MoneyRow = { amount: number; payments: number };
type FinancialReport = Omit<PeriodTotals, 'day'> & {
  periods: PeriodTotals[];
  services: (NamedService & MoneyRow & { id: string })[];
  employees: (MoneyRow & { id: string | null; name: string | null })[];
  methods: (MoneyRow & { method: string })[];
};
type ExpenseCategory = { id: string; name: string };
type Expense = { id: string; amount: number; day: string; description: string; category: string; category_id: string };
type Refresh = { version: number; reload: () => void };

export function FinancePanel({ version, reload }: Refresh) {
  const { t, i18n } = useTranslation();
  const [range, setRange] = useState({ start: dayOffset(localDay(), -30), end: dayOffset(localDay(), 30), period: 'day' });
  const parameters = query(range);
  const report = useRemote<FinancialReport>('/admin/finance?' + parameters, version);
  const currency = (value: number) => money(value, i18n.language);
  const date = (value: string) => calendarDay(value, i18n.language);
  function filters(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    setRange({ start: String(form.get('start')), end: String(form.get('end')), period: String(form.get('period')) as Period });
  }
  return <div className="flow">
    <div className="between"><h1>{t('finance')}</h1>
      {report.data && <a className="button secondary" href={'/api/admin/finance.csv?' + parameters} download>
        <Download size={17} aria-hidden="true" />{t('export')}</a>}
    </div>
    <form className="card admin-filters" onSubmit={filters}>
      <Field label={t('from')}><input type="date" name="start" required defaultValue={range.start} /></Field>
      <Field label={t('to')}><input type="date" name="end" required defaultValue={range.end} /></Field>
      <Field label={t('groupBy')}><Select name="period" defaultValue={range.period}>
        <option value="day">{t('daily')}</option><option value="week">{t('weekly')}</option><option value="month">{t('monthly')}</option>
      </Select></Field>
      <button className="button secondary">{t('search')}</button>
    </form>
    <RemoteState remote={report}>{(data) => <>
      <div className="metrics metrics-v11">{(['actual', 'projected', 'expenses', 'net'] as const).map((key) =>
        <article className="card metric" key={key}><h2>{t(key)}</h2><strong className="money">{currency(data[key])}</strong></article>)}</div>
      <section className="card flow"><h2>{t('revenue')}</h2><div className="table-scroll"><table>
        <thead><tr>{['day', 'actual', 'projected', 'expenses', 'net', 'reservationsNav', 'cancelled'].map((key) => <th key={key}>{t(key)}</th>)}</tr></thead>
        <tbody>{data.periods.map((item) => <tr key={item.day}>
          <th scope="row">{date(item.day)}</th>{(['actual', 'projected', 'expenses', 'net'] as const).map((key) =>
            <td key={key} className="money">{currency(item[key])}</td>)}<td>{item.bookings}</td><td>{item.cancelled}</td>
        </tr>)}</tbody>
      </table></div></section>
      <div className="admin-columns">
        <Breakdown label="serviceRevenue" rows={data.services.map((item) => ({ ...item, label: serviceName(item, i18n.language) }))} />
        <Breakdown label="employeeRevenue" rows={data.employees.map((item) => ({ ...item, id: item.id ?? 'unassigned', label: item.name ?? t('unknownEmployee') }))} />
        <Breakdown label="paymentMethods" rows={data.methods.map((item) => ({ ...item, id: item.method, label: t(item.method) }))} />
      </div>
    </>}</RemoteState>
    <ExpensePanel key={range.start + range.end} start={range.start} end={range.end} version={version} reload={reload} />
  </div>;
}

function Breakdown({ label, rows }: { label: string; rows: (MoneyRow & { id: string; label: string })[] }) {
  const { t, i18n } = useTranslation();
  return <section className="card flow"><h2>{t(label)}</h2>
    {rows.length ? <ul className="flow">{rows.map((item) => <li key={item.id} className="between">
      <span>{item.label}</span><strong className="money">{money(item.amount, i18n.language)}</strong>
    </li>)}</ul> : <Empty />}
  </section>;
}

function ExpensePanel({ start, end, version, reload }: Refresh & { start: string; end: string }) {
  const { t, i18n } = useTranslation();
  const [category, setCategory] = useState('');
  const [offset, setOffset] = useState(0);
  const [editing, setEditing] = useState<Expense | 'new'>();
  const [editingCategory, setEditingCategory] = useState<ExpenseCategory | 'new'>();
  const action = useAction();
  const categoryAction = useAction();
  const data = useRemote<ExpenseCategory[]>('/admin/expense-categories', version);
  const expenses = useRemote<Page<Expense>>('/admin/expenses?' + query({ start, end, offset, ...(category ? { category_id: category } : {}) }), version);
  const expense = editing && editing !== 'new' ? editing : undefined;
  const categoryRecord = editingCategory && editingCategory !== 'new' ? editingCategory : undefined;
  function save(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    const amount = parseQapik(form.get('amount'));
    if (!amount) { action.setError('invalid_money'); return; }
    void action.act(() => api(expense ? '/admin/expenses/' + expense.id : '/admin/expenses',
      expense ? 'PUT' : 'POST', { day: form.get('day'), category_id: form.get('category_id'),
        amount, description: form.get('description') }),
    () => { setEditing(undefined); reload(); }, 'saved');
  }
  function saveCategory(event: FormEvent<HTMLFormElement>) {
    const form = formData(event);
    void categoryAction.act(() => api(categoryRecord ? '/admin/expense-categories/' + categoryRecord.id : '/admin/expense-categories',
      categoryRecord ? 'PUT' : 'POST', { name: form.get('name') }), () => { setEditingCategory(undefined); reload(); });
  }
  return <section className="card flow">
    <div className="between"><h2>{t('expenses')}</h2>
      <button type="button" className="button primary" disabled={!data.data?.length} onClick={() => setEditing('new')}>
        <Plus size={17} aria-hidden="true" />{t('addExpense')}</button>
    </div>
    <ErrorMessage code={action.error} />
    <RemoteState remote={data}>{(categories) => <>
      {editing && <form key={expense?.id ?? 'new'} onSubmit={save} className="flow record">
        <div className="form-grid">
          <Field label={t('day')}><input name="day" type="date" required defaultValue={expense?.day ?? localDay()} /></Field>
          <Field label={t('category')}><Select name="category_id" required defaultValue={expense?.category_id ?? category}>
            <option value="">{t('category')}</option>
            {categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}
          </Select></Field>
          <Field label={t('amount')}><input name="amount" type="number" min="0.01" max="1000000" step="0.01" required
            defaultValue={expense ? expense.amount / 100 : undefined} /></Field>
          <Field label={t('description')}><input name="description" minLength={2} maxLength={250} required defaultValue={expense?.description} /></Field>
        </div>
        <div className="actions"><button className="button primary" disabled={action.busy}>{t('save')}</button>
          <button className="button secondary" type="button" onClick={() => setEditing(undefined)}>{t('cancel')}</button></div>
      </form>}
      <Field label={t('category')}><Select value={category} onChange={(event) => { setCategory(event.target.value); setOffset(0); }}>
        <option value="">{t('all')}</option>
        {categories.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
      </Select></Field>
      <RemoteState remote={expenses}>{(page) => <>
        {page.items.length ? <div className="table-scroll"><table><thead><tr>
          {['day', 'category', 'description', 'amount', 'actions'].map((key) => <th scope="col" key={key}>{t(key)}</th>)}
        </tr></thead><tbody>{page.items.map((item) => <tr key={item.id}>
          <td>{calendarDay(item.day, i18n.language)}</td><td>{item.category}</td><td>{item.description}</td><td className="money">{money(item.amount, i18n.language)}</td>
          <td><div className="actions">
            <button className="button secondary" type="button" onClick={() => setEditing(item)}>{t('edit')}</button>
            <button className="button secondary" type="button" disabled={action.busy} onClick={() => {
              if (window.confirm(t('removeConfirm'))) void action.act(() => api('/admin/expenses/' + item.id, 'DELETE'), reload);
            }}>{t('delete')}</button>
          </div></td>
        </tr>)}</tbody></table></div> : <Empty />}
        <PageButtons offset={offset} onChange={setOffset} more={page.has_more} />
      </>}</RemoteState>
      <div className="between"><h3>{t('expenseCategories')}</h3>
        <button className="button secondary" type="button" onClick={() => setEditingCategory('new')}>{t('add')}</button></div>
      <ErrorMessage code={categoryAction.error} />
      {editingCategory && <form key={categoryRecord?.id ?? 'new'} className="actions" onSubmit={saveCategory}>
        <Field label={t('name')}><input name="name" minLength={2} maxLength={100} required defaultValue={categoryRecord?.name} /></Field>
        <button className="button primary" disabled={categoryAction.busy}>{t('save')}</button>
        <button className="button secondary" type="button" onClick={() => setEditingCategory(undefined)}>{t('cancel')}</button>
      </form>}
      {categories.length ? <ul className="capacity-list">{categories.map((item) => <li key={item.id}>
        {item.name}<div className="actions">
          <button type="button" className="button secondary" onClick={() => setEditingCategory(item)}>{t('edit')}</button>
          <button type="button" className="button secondary" disabled={categoryAction.busy} onClick={() => {
            if (window.confirm(t('removeConfirm'))) void categoryAction.act(() => api('/admin/expense-categories/' + item.id, 'DELETE'),
              () => { if (category === item.id) { setCategory(''); setOffset(0); } reload(); });
          }}>{t('delete')}</button>
        </div>
      </li>)}</ul> : <Empty />}
    </>}</RemoteState>
  </section>;
}
