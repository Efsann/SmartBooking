import { useEffect, useRef, useState, type FormEvent } from 'react';
import { CalendarDays, Check } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { api, errorCode, query, useAction, useRemote } from './api';
import { dateLabel, dayOffset, localDay, money, serviceName } from './format';
import { Success } from './Public';
import type { Catalog, Receipt } from './types';
import { Empty, ErrorMessage, Field, RemoteState, Select, SlotChoices } from './ui';

function Wizard({ catalog }: { catalog: Catalog }) {
  const { t, i18n } = useTranslation();
  const [step, setStep] = useState(0);
  const [service, setService] = useState(() => {
    const initial = new URLSearchParams(location.search).get('service');
    return catalog.services.find((item) => item.id === initial)?.id ?? '';
  });
  const [staff, setStaff] = useState('');
  const [day, setDay] = useState(localDay);
  const [slot, setSlot] = useState('');
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [receipt, setReceipt] = useState<Receipt>();
  const action = useAction();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => { if (step > 0) heading.current?.focus(); }, [step]);
  const phases = [
    { title: 'service', short: 'service' },
    { title: 'employee', short: 'stepStaff' },
    { title: 'chooseSlot', short: 'stepTime' },
    { title: 'contactDetails', short: 'stepDetails' },
    { title: 'reviewBooking', short: 'stepReview' },
  ];
  const offering = catalog.services.find((item) => item.id === service);
  const qualified = catalog.employees.filter((item) => item.service_ids.includes(service));
  const provider = qualified.find((item) => item.id === staff);
  const path = service && provider && day && step >= 2 ? '/availability?' + query({ service_id: service, employee_id: staff, day }) : null;
  const times = useRemote<{ slots: string[] }>(path);
  const slotValid = times.data?.slots.includes(slot) ?? false;
  const complete = [Boolean(offering), Boolean(provider), slotValid, name.trim().length >= 2 && phone.trim().length >= 7, slotValid][step];

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!complete) return;
    if (step < phases.length - 1) { setStep(step + 1); return; }
    void action.act(async () => {
      try {
        return await api<Receipt>('/bookings', 'POST', { name, phone, service_id: service, employee_id: staff, starts_at: slot });
      } catch (error) {
        if (['slot_taken', 'outside_working_hours'].includes(errorCode(error))) {
          setSlot(''); times.refresh(); setStep(2);
        }
        if (errorCode(error) === 'invalid_input') setStep(3);
        throw error;
      }
    }, setReceipt);
  }

  if (receipt) return <Success receipt={receipt} walkIn={false} />;
  return <div className="booking-layout">
    <section className="card flow">
      <ol className="wizard-progress" aria-label={t('book')}>
        {phases.map((phase, index) => <li key={phase.title} aria-current={index === step ? 'step' : undefined}>
          <span className={index < step ? 'step-marker step-done' : 'step-marker'}>
            {index < step ? <Check size={18} aria-hidden="true" /> : index + 1}
          </span>
          <span className="step-label">{t(phase.title)}</span>
          <span className="step-short">{t(phase.short)}</span>
        </li>)}
      </ol>
      <h2 ref={heading} tabIndex={-1}>{t(phases[step].title)}</h2>
      <form className="flow" onSubmit={submit}>
        {step === 0 && <Field label={t('service')}><Select required value={service} onChange={(event) => {
          setService(event.target.value); setStaff(''); setSlot('');
        }}>
          <option value="">{t('chooseService')}</option>
          {catalog.services.map((item) => <option key={item.id} value={item.id}>{serviceName(item, i18n.language)} · {money(item.price, i18n.language)}</option>)}
        </Select></Field>}
        {step === 1 && <>
          <Field label={t('employee')}><Select required value={staff} onChange={(event) => { setStaff(event.target.value); setSlot(''); }}>
            <option value="">{t('chooseEmployee')}</option>
            {qualified.map((worker) => <option key={worker.id} value={worker.id}>{worker.name}</option>)}
          </Select></Field>
          {!qualified.length && <Empty label="noQualifiedStaff" />}
        </>}
        {step === 2 && <>
          <Field label={t('day')} hint={t('localTime')}><input type="date" value={day} min={localDay()}
            max={dayOffset(localDay(), catalog.booking_days)} required onChange={(event) => { setDay(event.target.value); setSlot(''); }} /></Field>
          <RemoteState remote={times}>{(data) => <SlotChoices values={data.slots} selected={slot} change={setSlot} />}</RemoteState>
        </>}
        {step === 3 && <div className="form-grid">
          <Field label={t('name')}><input value={name} onChange={(event) => setName(event.target.value)} required minLength={2} maxLength={100} autoComplete="name" /></Field>
          <Field label={t('phone')} hint={t('phoneHint')}><input value={phone} onChange={(event) => setPhone(event.target.value)}
            type="tel" required minLength={7} maxLength={24} autoComplete="tel" /></Field>
        </div>}
        {step === 4 && <>
          <dl className="booking-confirmation">
            <div><dt>{t('service')}</dt><dd>{offering && serviceName(offering, i18n.language)}</dd></div>
            <div><dt>{t('employee')}</dt><dd>{provider?.name}</dd></div>
            <div><dt>{t('dateTime')}</dt><dd>{slot && dateLabel(slot, i18n.language)} · {t('localTime')}</dd></div>
            <div><dt>{t('price')}</dt><dd className="money">{offering && money(offering.price, i18n.language)}</dd></div>
            <div><dt>{t('name')}</dt><dd>{name}</dd></div>
            <div><dt>{t('phone')}</dt><dd>{phone}</dd></div>
          </dl>
          <p className="muted">{t('saveLink')}</p>
        </>}
        <ErrorMessage code={action.error} />
        <div className="actions">
          {step > 0 && <button type="button" className="button secondary" disabled={action.busy} onClick={() => setStep(step - 1)}>{t('previous')}</button>}
          <button className="button primary" type="submit" disabled={action.busy || !complete}>
            {t(action.busy ? 'loading' : step === 4 ? 'submitBooking' : 'next')}
          </button>
        </div>
      </form>
    </section>
    {step < 4 && <aside className="card flow booking-review"><h2><CalendarDays size={20} aria-hidden="true" /> {t('visitSummary')}</h2>
      {offering ? <><strong>{serviceName(offering, i18n.language)}</strong>
        <p><span className="money">{money(offering.price, i18n.language)}</span> · {t('minutes', { count: offering.duration })}</p></> : <p className="muted">{t('chooseService')}</p>}
      {provider && <p>{provider.name}</p>}
      {slot && <p>{dateLabel(slot, i18n.language)} · {t('localTime')}</p>}
    </aside>}
  </div>;
}

export function BookingWizard() {
  const { t } = useTranslation();
  const catalog = useRemote<Catalog>('/catalog');
  return <main id="main" className="container public-page flow">
    <h1>{t('bookingTitle')}</h1>
    {catalog.data?.demo && <p className="demo">{t('demo')}</p>}
    <RemoteState remote={catalog}>{(data) => <Wizard catalog={data} />}</RemoteState>
  </main>;
}
