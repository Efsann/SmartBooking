import { useState } from 'react';
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useTranslation } from 'react-i18next';
import { query, useRemote } from '../api';
import { calendarDay, dayOffset, localDay, money, serviceName } from '../format';
import type { NamedService } from '../types';
import { Empty, ErrorMessage, Field, RemoteState } from '../ui';

type Datum = { day: string; actual: number; projected: number; expenses: number; bookings: number; cancelled: number };
type Insights = { periods: Datum[]; actual: number; expenses: number; net: number; bookings: number; projected: number;
  statuses: { status: string; total: number }[];
  popular: (NamedService & { id: string; total: number })[];
  employees: { id: string; name: string; completed: number; total: number }[] };
const presets = ['today', 'week', 'month', 'custom'] as const;
const colors = ['var(--accent)', 'var(--chart-blue)'];
const tooltipStyle = { background: 'var(--surface)', color: 'var(--text)', borderColor: 'var(--border)' };

export function DashboardInsights({ version }: { version: number }) {
  const { t, i18n } = useTranslation();
  const today = localDay();
  const [active, setActive] = useState<typeof presets[number]>('week');
  const [custom, setCustom] = useState({ start: dayOffset(today, -6), end: today });
  const weekday = (new Date(today + 'T12:00:00Z').getUTCDay() + 6) % 7;
  const weekStart = dayOffset(today, -weekday);
  const monthStart = today.slice(0, 8) + '01';
  const nextMonth = new Date(monthStart + 'T12:00:00Z');
  nextMonth.setUTCMonth(nextMonth.getUTCMonth() + 1);
  const range = {
    today: { start: today, end: today },
    week: { start: weekStart, end: dayOffset(weekStart, 6) },
    month: { start: monthStart, end: dayOffset(nextMonth.toISOString().slice(0, 10), -1) },
    custom,
  }[active];
  const valid = range.start && range.end && range.end >= range.start && range.end <= dayOffset(range.start, 365);
  const grouped = valid && range.end > dayOffset(range.start, 62) ? 'week' : 'day';
  const insights = useRemote<Insights>(valid ? '/admin/dashboard/insights?' + query({ ...range, period: grouped }) : null, version, 30000);
  const language = i18n.language;
  const currency = (value: number) => money(value, language);
  return <section className="flow" aria-labelledby="performance-heading">
    <div className="between"><h2 id="performance-heading">{t('reportRange')}</h2>
      <div className="actions" role="group" aria-label={t('dateFilter')}>
        {presets.map((value) => <button key={value} type="button" className={'button ' + (value === active ? 'primary' : 'secondary')}
          aria-pressed={value === active} onClick={() => setActive(value)}>{t(value)}</button>)}
      </div></div>
    {active === 'custom' && <div className="card actions">
      <Field label={t('from')}><input type="date" value={custom.start} onChange={(event) => setCustom({ ...custom, start: event.target.value })} /></Field>
      <Field label={t('to')}><input type="date" value={custom.end} onChange={(event) => setCustom({ ...custom, end: event.target.value })} /></Field>
    </div>}
    {!valid && <ErrorMessage code="invalid_date_range" />}
    <RemoteState remote={insights}>{(data) => <>
      <div className="metrics metrics-v11">
        {(['actual', 'projected', 'expenses', 'net'] as const).map((key) =>
          <article key={key} className="card metric"><h2>{t(key)}</h2><strong className="money">{currency(data[key])}</strong></article>)}
        {([['reservationsNav', data.bookings],
          ['completedVisits', data.statuses.find((item) => item.status === 'completed')?.total ?? 0],
          ['cancelledVisits', data.statuses.find((item) => item.status === 'cancelled')?.total ?? 0]] as const).map(([key, value]) =>
          <article key={key} className="card metric"><h2>{t(key)}</h2><strong>{value}</strong></article>)}
      </div>
      <div className="dashboard-charts">
        <Trend label={t('revenueOverTime')} data={data.periods} series={[['actual', t('actual')], ['projected', t('projected')]]} currency />
        <Trend label={t('bookingTrends')} data={data.periods} series={[['bookings', t('reservationsNav')], ['cancelled', t('cancelled')]]} />
        <Breakdown label={t('statusDistribution')} rows={data.statuses.map(({ status, total }) => ({ id: status, label: t(status), total }))} />
        <Breakdown label={t('popularServices')} rows={data.popular.map((row) => ({ ...row, label: serviceName(row, language) }))} />
        <Breakdown label={t('employeePerformance')} rows={data.employees.map(({ id, name, completed, total }) =>
          ({ id, label: name, total: completed, maximum: total }))} />
        <Trend label={t('revenueExpenses')} data={data.periods} series={[['actual', t('actual')], ['expenses', t('expenses')]]} currency bars />
      </div>
    </>}</RemoteState>
  </section>;
}

function Trend({ label, data, series, currency, bars }: { label: string; data: Datum[];
  series: [Exclude<keyof Datum, 'day'>, string][]; currency?: boolean; bars?: boolean }) {
  const { i18n } = useTranslation();
  const day = (value: string) => calendarDay(value, i18n.language, false);
  const axes = <>
    <CartesianGrid vertical={false} stroke="var(--border)" />
    <XAxis dataKey="day" tickFormatter={day} tick={{ fill: 'var(--muted)', fontSize: 12 }} minTickGap={20} />
    <YAxis allowDecimals={false} tickFormatter={(value: number) => String(currency ? value / 100 : value)}
      tick={{ fill: 'var(--muted)', fontSize: 12 }} width={50} />
    <Tooltip labelFormatter={(value) => day(String(value))} formatter={(value) => currency ? money(Number(value), i18n.language) : String(value)}
      contentStyle={tooltipStyle} />
    <Legend />
  </>;
  const Chart = bars ? BarChart : LineChart;
  return <section className="card flow"><h3>{label}</h3>
    {data.some((item) => series.some(([key]) => item[key] !== 0)) ? <div className="dashboard-chart" aria-label={label}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0} initialDimension={{ width: 480, height: 235 }}>
        <Chart data={data} accessibilityLayer>
          {axes}
          {series.map(([key, name], index) => bars
            ? <Bar key={key} dataKey={key} name={name} fill={colors[index]} radius={[4, 4, 0, 0]} isAnimationActive={false} />
            : <Line key={key} dataKey={key} name={name} stroke={colors[index]} strokeWidth={2.5} isAnimationActive={false} />)}
        </Chart>
      </ResponsiveContainer>
    </div> : <Empty label="chartEmpty" />}
  </section>;
}

function Breakdown({ label, rows }: { label: string; rows: { id: string; label: string; total: number; maximum?: number }[] }) {
  const { t } = useTranslation();
  const comparison = rows.some((row) => row.maximum !== undefined);
  return <section className="card flow"><h3>{label}</h3>{rows.length
    ? <>
      <div className="dashboard-chart" aria-label={label}>
        <ResponsiveContainer width="100%" height="100%" minWidth={0} initialDimension={{ width: 480, height: 235 }}>
          <BarChart data={rows} layout="vertical" accessibilityLayer>
            <CartesianGrid horizontal={false} stroke="var(--border)" />
            <XAxis type="number" allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 12 }} />
            <YAxis type="category" dataKey="label" width={115} tick={{ fill: 'var(--muted)', fontSize: 11 }}
              tickFormatter={(value: string) => value.length > 17 ? value.slice(0, 16) + '…' : value} />
            <Tooltip contentStyle={tooltipStyle} />
            {comparison && <Legend />}
            {comparison && <Bar dataKey="maximum" name={t('reservationsNav')} fill={colors[1]} isAnimationActive={false} />}
            <Bar dataKey="total" name={t(comparison ? 'completed' : 'reservationsNav')} fill={colors[0]} isAnimationActive={false} />
          </BarChart>
        </ResponsiveContainer>
      </div>
      <details><summary>{t('chartValues')}</summary>
        <ul className="dashboard-breakdown">{rows.map((row) => <li key={row.id} className="between">
          <span>{row.label}</span><strong>{row.total}{row.maximum !== undefined && ' / ' + row.maximum}</strong>
        </li>)}</ul>
      </details>
    </> : <Empty label="chartEmpty" />}</section>;
}
