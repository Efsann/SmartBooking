import { cloneElement, useId, type FormEvent, type ReactElement, type ReactNode } from 'react';
import { AlertCircle, ChevronDown, Inbox, LoaderCircle } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { Remote } from './api';
import { timeLabel } from './format';

export function Field({ label, children, hint }: { label: string; children: ReactElement<{ id?: string; 'aria-describedby'?: string }>; hint?: string }) {
  const id = useId();
  const hintId = hint ? id + '-hint' : undefined;
  return <div className="field"><label htmlFor={id}>{label}</label>
    {cloneElement(children, { id, 'aria-describedby': hintId })}{hint && <small id={hintId}>{hint}</small>}</div>;
}

export function Select({ children, ...props }: React.ComponentProps<'select'>) {
  return <span className="select-wrap"><select {...props}>{children}</select><ChevronDown size={16} aria-hidden="true" /></span>;
}

export function ErrorMessage({ code }: { code?: string }) {
  const { t } = useTranslation();
  return code ? <div className="notice error" role="alert"><AlertCircle size={18} aria-hidden="true" />{t(code, { defaultValue: t('error') })}</div> : null;
}

export function Loading() {
  const { t } = useTranslation();
  return <p className="state" role="status"><LoaderCircle size={17} className="animate-spin" aria-hidden="true" />{t('loading')}</p>;
}

export function Empty({ label }: { label?: string }) {
  const { t } = useTranslation();
  return <p className="state empty-state"><Inbox size={18} aria-hidden="true" />{t(label ?? 'noData')}</p>;
}

export function RemoteState<T>({ remote, children }: { remote: Remote<T>; children: (data: T) => ReactNode }) {
  const { t } = useTranslation();
  return <>{remote.error && <div className="remote-error"><ErrorMessage code={remote.error} />
    {!remote.data && <button type="button" className="button secondary" onClick={remote.refresh}>{t('retry')}</button>}</div>}
    {remote.loading && <Loading />}{remote.data !== undefined && children(remote.data)}</>;
}

export function StatusChip({ value }: { value: string }) {
  const { t } = useTranslation();
  return <span className={'status status-' + value}>{t(value, { defaultValue: t('unknownStatus') })}</span>;
}

export function ContactFields() {
  const { t } = useTranslation();
  return <div className="form-grid">
    <Field label={t('name')}><input name="name" required minLength={2} maxLength={100} autoComplete="name" /></Field>
    <Field label={t('phone')} hint={t('phoneHint')}><input name="phone" type="tel" required minLength={7} maxLength={24} autoComplete="tel" /></Field>
  </div>;
}

export function formData(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  return new FormData(event.currentTarget);
}

export function SlotChoices({ values, selected, change }: {
  values: string[]; selected: string; change: (slot: string) => void;
}) {
  const { t, i18n } = useTranslation();
  if (!values.length) return <Empty label="noSlots" />;
  return <fieldset><legend>{t('availableTimes')}</legend><div className="slots">
    {values.map((slot) => <label className="slot" key={slot}>
      <input type="radio" name="slot" value={slot} checked={selected === slot} onChange={() => change(slot)} required />
      <span>{timeLabel(slot, i18n.language)}</span>
    </label>)}
  </div></fieldset>;
}
