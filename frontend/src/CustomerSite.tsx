import { useEffect, useState } from 'react';
import { Brush, CalendarDays, Clock3, ExternalLink, ListOrdered, MapPin, Maximize2, Phone, Scissors, Sparkles, Waves } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useRemote } from './api';
import { locale, money, profession, serviceName, timeInput, weekdayLabel } from './format';
import type { Catalog, Employee, QueueBoardData, Service, Shift } from './types';
import { Empty, Field, RemoteState, Select, StatusChip } from './ui';

export function Hours({ rows }: { rows: Shift[] }) {
  const { t, i18n } = useTranslation();
  if (!rows.length) return <Empty label="noShifts" />;
  const days = [...new Set(rows.map((row) => row.weekday))].sort((a, b) => a - b);
  return <dl className="hours">
    {days.map((day) => <div key={day}><dt>{weekdayLabel(day, i18n.language, true)}</dt>
      <dd>{rows.filter((row) => row.weekday === day).map((row) => timeInput(row.starts) + '–' + timeInput(row.ends)).join(', ')}</dd>
    </div>)}
  </dl>;
}

function serviceIcon(item: Service, slug: string | undefined) {
  const name = item.name_en.toLowerCase();
  if (/manicure|pedicure|nail/.test(name)) return Brush;
  if (slug === 'beauty' || slug === 'color') return Sparkles;
  if (slug === 'hair') return Waves;
  return Scissors;
}

export function EmployeeAvatar({ worker }: { worker: Employee }) {
  const [failed, setFailed] = useState(false);
  return <span className="avatar" aria-hidden="true">
    {worker.has_photo && !failed
      ? <img src={'/api/employee-photos/' + worker.id} alt="" loading="lazy" onError={() => setFailed(true)} />
      : worker.name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join('')}
  </span>;
}

function Services({ catalog, preview }: { catalog: Catalog; preview: boolean }) {
  const { t, i18n } = useTranslation();
  const [category, setCategory] = useState('');
  const [search, setSearch] = useState('');
  const language = i18n.language;
  const categoryNames = new Map(catalog.categories.map((item) => [item.id, serviceName(item, language)]));
  const description = language === 'az' ? 'description_az' : 'description_en';
  const items = (preview ? catalog.services.slice(0, 3) : catalog.services).filter((item) =>
    (!category || (item.category_id ?? 'other') === category)
    && [serviceName(item, language), item[description], categoryNames.get(item.category_id ?? '') ?? '']
      .join(' ').toLocaleLowerCase(locale(language)).includes(search.trim().toLocaleLowerCase(locale(language))));
  return <section className="site-section flow" aria-labelledby="service-heading">
    <div className="between"><h2 id="service-heading">{t('catalog')}</h2>
      {preview && catalog.services.length > 3 && <a className="button secondary" href="/services">{t('explore')}</a>}</div>
    {!preview && <div className="form-grid catalog-search">
      <Field label={t('searchServices')}><input type="search" value={search} maxLength={100}
        onChange={(event) => setSearch(event.target.value)} /></Field>
      <Field label={t('category')}><Select value={category} onChange={(event) => setCategory(event.target.value)}>
        <option value="">{t('allCategories')}</option>
        {catalog.categories.map((item) => <option key={item.id} value={item.id}>{serviceName(item, language)}</option>)}
        {catalog.services.some((item) => !item.category_id) && <option value="other">{t('uncategorized')}</option>}
      </Select></Field>
    </div>}
    {items.length ? <div className="service-grid">{items.map((item) => {
      const Icon = serviceIcon(item, catalog.categories.find((category) => category.id === item.category_id)?.slug);
      return <article className="card service-card flow" key={item.id}>
      <div className="inline service-eyebrow"><span className="tile-icon"><Icon size={20} aria-hidden="true" /></span>
        <small>{categoryNames.get(item.category_id ?? '') ?? t('uncategorized')}</small></div>
      <h3>{serviceName(item, language)}</h3>
      {item[description] && <p className="muted">{item[description]}</p>}
      <div className="between service-pricing"><strong className="money">{money(item.price, language)}</strong>
        <span className="muted inline"><Clock3 size={16} aria-hidden="true" />{t('minutes', { count: item.duration })}</span></div>
      {catalog.employees.some((worker) => worker.service_ids.includes(item.id))
        ? <a className="button secondary" href={'/book?service=' + item.id}>{t('book')}</a>
        : <p className="muted">{t('noQualifiedStaff')}</p>}
    </article>; })}</div> : <Empty label={catalog.services.length ? 'noMatches' : 'noServices'} />}
  </section>;
}

function Specialists({ catalog, preview }: { catalog: Catalog; preview: boolean }) {
  const { t, i18n } = useTranslation();
  const workers = preview ? catalog.employees.slice(0, 3) : catalog.employees;
  return <section className="site-section flow" aria-labelledby="staff-heading">
    <div className="between"><h2 id="staff-heading">{t('specialists')}</h2>
      {preview && catalog.employees.length > 3 && <a className="button secondary" href="/team">{t('specialists')}</a>}</div>
    {workers.length ? <div className="service-grid">{workers.map((worker) => {
      const skills = catalog.services.filter((item) => worker.service_ids.includes(item.id));
      const summary = i18n.language === 'az' ? worker.bio_az : worker.bio_en;
      return <article className="card specialist-card flow" key={worker.id}>
        <div className="specialist-title"><EmployeeAvatar worker={worker} />
          <div><h3>{worker.name}</h3><small>{profession(worker.title, worker.title_az, i18n.language)}</small></div></div>
        {summary && <p>{summary}</p>}
        {skills.length > 0 && <ul className="skill-list">{skills.map((item) => <li key={item.id}>{serviceName(item, i18n.language)}</li>)}</ul>}
        <details><summary>{t('schedules')}</summary><Hours rows={worker.working_hours ?? []} /></details>
      </article>;
    })}</div> : <Empty label="noEmployees" />}
  </section>;
}

export function CustomerSite({ page = 'home' }: { page?: 'home' | 'services' | 'team' }) {
  const { t, i18n } = useTranslation();
  const catalog = useRemote<Catalog>('/catalog');
  return <main id="main" className="container public-page">
    <RemoteState remote={catalog}>{(data) => <>
      {page === 'home' && <section className="welcome">
        <div className="welcome-text">
          {data.demo && <p className="demo">{t('demo')}</p>}
          <p className="welcome-business">{data.name}</p>
          <h1>{t('welcomeTitle')}</h1><p>{t('welcomeText')}</p>
          <div className="actions">
            <a className="button primary" href="/book"><CalendarDays size={19} aria-hidden="true" />{t('book')}</a>
            <a className="button welcome-secondary" href="/queue"><ListOrdered size={19} aria-hidden="true" />{t('walkIn')}</a>
          </div>
        </div>
        <img className="welcome-visual" src="/salon-studio.svg" alt="" width={680} height={480} fetchPriority="high" />
      </section>}
      {page !== 'home' && <h1 className="page-title">{t(page === 'services' ? 'explore' : 'specialists')}</h1>}
      {page !== 'team' && <Services catalog={data} preview={page === 'home'} />}
      {page !== 'services' && <Specialists catalog={data} preview={page === 'home'} />}
      {page === 'home' && <div id="contact" className="site-section public-grid">
        <section className="card flow"><h2>{t('contact')}</h2>
          {data.profile[i18n.language === 'az' ? 'description_az' : 'description_en'] &&
            <p>{data.profile[i18n.language === 'az' ? 'description_az' : 'description_en']}</p>}
          {data.profile.address && <p className="inline"><MapPin size={17} aria-hidden="true" />{data.profile.address}</p>}
          {data.profile.phone && <a className="inline" href={'tel:' + data.profile.phone}><Phone size={17} aria-hidden="true" />{data.profile.phone}</a>}
          {[['website', data.profile.website], ['social', data.profile.social_url]].map(([label, link]) => link &&
            <a className="inline" href={link} key={label}><ExternalLink size={17} aria-hidden="true" />{t(label)}</a>)}
          <h3>{t('hours')}</h3><Hours rows={data.profile.opening_hours} />
          <p className="muted">{t('bookingHoursNote')}</p>
        </section>
        <section className="card flow"><h2>{t('faq')}</h2>
          {['faqBooking', 'faqChange', 'faqQueue'].map((item) =>
            <details className="faq" key={item}><summary>{t(item)}</summary><p className="muted">{t(item + 'Answer')}</p></details>)}
        </section>
      </div>}
    </>}</RemoteState>
  </main>;
}

export function QueueDisplay({ full = false }: { full?: boolean }) {
  const { t } = useTranslation();
  const board = useRemote<QueueBoardData>('/queue/board', 0, 10000);
  const [error, setError] = useState(false);
  const [expanded, setExpanded] = useState(false);
  useEffect(() => {
    if (!full) return;
    const update = () => setExpanded(Boolean(document.fullscreenElement));
    document.addEventListener('fullscreenchange', update);
    return () => document.removeEventListener('fullscreenchange', update);
  }, [full]);
  async function toggle() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await document.querySelector('.queue-screen')?.requestFullscreen();
      setError(false);
    } catch { setError(true); }
  }
  const body = <section className={'queue-screen flow ' + (full ? 'queue-screen-full' : 'card')} aria-label={t('board')}>
    <div className="between"><div><h2>{t('board')}</h2><p className="muted">{t('displayNote')}</p></div>
      {full ? document.fullscreenEnabled && <button className="button secondary" type="button" onClick={() => void toggle()}>
        <Maximize2 size={18} aria-hidden="true" />{t(expanded ? 'leaveScreen' : 'screen')}</button>
        : <a className="button secondary" href="/display"><Maximize2 size={18} aria-hidden="true" />{t('board')}</a>}
    </div>
    {error && <p className="notice error" role="alert">{t('error')}</p>}
    <RemoteState remote={board}>{(data) => <>
      {full && <h3>{data.business}</h3>}
      <div className="board-grid">
        {([['calledTickets', data.called], ['servingNow', data.serving], ['waitingTickets', data.waiting], ['recentlyCompleted', data.completed]] as const)
          .map(([label, tickets]) => <article key={label} className="board-column flow">
            <h3>{t(label)}</h3>{tickets.length ? <ol>{tickets.map((ticket) => <li key={ticket}>{ticket}</li>)}</ol> : <Empty />}
          </article>)}
      </div>
      <p className="muted">{t('nextWait')} · {data.estimated_minutes === null ? '—' : t('minutes', { count: data.estimated_minutes })}</p>
      <h3>{t('capacity')}</h3>
      {data.employees.length ? <ul className="capacity-list">{data.employees.map((person) => <li key={person.id}>
        <span>{person.name}</span><StatusChip value={person.status} />
      </li>)}</ul> : <Empty label="noEmployees" />}
    </>}</RemoteState>
  </section>;
  return full ? <main id="main" className="container public-page">{body}</main> : body;
}
