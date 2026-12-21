import { useEffect, useState } from 'react';
import { Banknote, CalendarRange, Download, TrendingUp } from 'lucide-react';
import QRCode from 'qrcode';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { useTranslation } from 'react-i18next';
import { query, useRemote } from '../api';
import { calendarDay, dateLabel, dayOffset, localDay, money } from '../format';
import type { Audit, Page, Report } from '../types';
import { Empty, ErrorMessage, Field, Loading, RemoteState, StatusChip } from '../ui';
import { PageButtons } from './Settings';

export function Overview({ version }: { version: number }) {
  const { t, i18n } = useTranslation();
  const [start, setStart] = useState(() => dayOffset(localDay(), -7));
  const [end, setEnd] = useState(() => dayOffset(localDay(), 7));
  const range = start && end && start <= end && end <= dayOffset(start, 92) ? query({ start, end }) : null;
  const report = useRemote<Report>(range ? '/admin/analytics?' + range : null, version);
  const language = i18n.language;
  const dayLabel = (day: string) => calendarDay(day, language, false);
  return <div className="flow">
    <div className="between"><h1>{t('overview')}</h1>
      {range && <a className="button secondary" href={'/api/admin/reports.csv?' + range}><Download size={17} />{t('export')}</a>}</div>
    <div className="card actions"><Field label={t('from')}><input type="date" value={start} onChange={(event) => setStart(event.target.value)} /></Field>
      <Field label={t('to')}><input type="date" value={end} onChange={(event) => setEnd(event.target.value)} /></Field></div>
    {!range && <ErrorMessage code="invalid_date_range" />}
    <RemoteState remote={report}>{(data) => <>
      <div className="metrics">
        <article className="card metric"><span className="tile-icon"><Banknote size={21} /></span><h2>{t('actual')}</h2>
          <strong>{money(data.actual, language)}</strong><p className="muted">{t('collected')}</p></article>
        <article className="card metric"><span className="tile-icon"><TrendingUp size={21} /></span><h2>{t('projected')}</h2>
          <strong>{money(data.projected, language)}</strong><p className="muted">{t('forecast')}</p></article>
        <article className="card metric"><span className="tile-icon"><CalendarRange size={21} /></span><h2>{t('visits')}</h2>
          <strong>{data.bookings}</strong></article>
      </div>
      <section className="card flow"><h2>{t('revenue')}</h2>
        {(data.actual > 0 || data.projected > 0) ? <div className="chart">
          <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 640, height: 280 }}>
            <BarChart data={data.daily} accessibilityLayer>
              <CartesianGrid vertical={false} stroke="var(--border)" />
              <XAxis dataKey="day" tickFormatter={dayLabel} tick={{ fill: 'var(--muted)' }} minTickGap={20} />
              <YAxis tickFormatter={(value: number) => String(value / 100) + ' ₼'} tick={{ fill: 'var(--muted)' }} />
              <Tooltip labelFormatter={(day) => dayLabel(String(day))}
                formatter={(value) => money(Number(value), language)}
                contentStyle={{ background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--text)' }} />
              <Legend />
              <Bar dataKey="actual" name={t('actual')} fill="var(--accent)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="projected" name={t('projected')} fill="var(--chart-blue)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer></div> : <Empty label="chartEmpty" />}
      </section>
      <section className="card flow"><h2>{t('reservations')}</h2>
        <dl className="status-grid">{Object.entries(data.statuses).map(([status, count]) =>
          <div key={status}><dt><StatusChip value={status} /></dt><dd>{count}</dd></div>)}</dl>
        {data.bookings > 0 && <div className="chart">
          <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 640, height: 280 }}>
            <BarChart data={data.daily} accessibilityLayer>
              <CartesianGrid vertical={false} stroke="var(--border)" />
              <XAxis dataKey="day" tickFormatter={dayLabel} tick={{ fill: 'var(--muted)' }} minTickGap={20} />
              <YAxis allowDecimals={false} tick={{ fill: 'var(--muted)' }} />
              <Tooltip labelFormatter={(day) => dayLabel(String(day))}
                contentStyle={{ background: 'var(--surface)', borderColor: 'var(--border)', color: 'var(--text)' }} />
              <Bar dataKey="bookings" name={t('visits')} fill="var(--chart-blue)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>}
      </section>
    </>}</RemoteState>
  </div>;
}

export function AuditPanel({ version }: { version: number }) {
  const { t, i18n } = useTranslation();
  const [offset, setOffset] = useState(0);
  const data = useRemote<Page<Audit>>('/admin/audit?' + query({ offset }), version);
  return <div className="flow"><h1>{t('auditLog')}</h1><section className="card flow">
    <RemoteState remote={data}>{(page) => <>
      {page.items.length ? <div className="table-scroll"><table><thead><tr>
        {['dateTime', 'action', 'event', 'operator'].map((key) => <th key={key} scope="col">{t(key)}</th>)}
      </tr></thead><tbody>{page.items.map((item) => <tr key={item.id}>
        <td>{dateLabel(item.happened_at, i18n.language)}</td><td>{t(item.action)}</td>
        <td>{t(item.entity)} {item.entity_id && <code title={item.entity_id}>{item.entity_id.slice(0, 8)}</code>}</td>
        <td>{item.actor ?? t('publicVisitor')}</td>
      </tr>)}</tbody></table></div> : <Empty />}
      <PageButtons offset={offset} onChange={setOffset} more={page.has_more} />
    </>}</RemoteState>
  </section></div>;
}

export function QrPanel() {
  const { t } = useTranslation();
  const [data, setData] = useState('');
  const [failure, setFailure] = useState(false);
  const address = location.origin + '/';
  useEffect(() => {
    let active = true;
    QRCode.toDataURL(address, { width: 400, margin: 4, errorCorrectionLevel: 'M' })
      .then((url) => { if (active) setData(url); }, () => { if (active) setFailure(true); });
    return () => { active = false; };
  }, [address]);
  return <div className="flow"><h1>{t('qr')}</h1><section className="card flow">
    <h2>{t('qrTitle')}</h2><p className="muted">{t('qrBody')}</p>
    {failure ? <ErrorMessage code="error" /> : data ? <>
      <img className="qr" width={240} height={240} src={data} alt={t('qrAlt')} />
      <div className="actions"><a href={data} className="button primary" download="smartbooking-qr.png"><Download size={17} />{t('downloadQr')}</a>
        <a href="/" className="button secondary">{t('book')}</a></div>
    </> : <Loading />}
  </section></div>;
}
