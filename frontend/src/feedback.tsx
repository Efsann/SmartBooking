import { createContext, useContext, useEffect, useId, useRef, useState, type ReactNode } from 'react';
import { CheckCircle2, X } from 'lucide-react';
import { useTranslation } from 'react-i18next';

const Confirmation = createContext<(message: string) => Promise<boolean>>(async () => false);
export const useConfirm = () => useContext(Confirmation);

export function ReleaseFeedback({ children }: { children: ReactNode }) {
  const { t } = useTranslation();
  const [message, setMessage] = useState('');
  const [toast, setToast] = useState('');
  const name = useId();
  const dialog = useRef<HTMLDialogElement>(null);
  const answer = useRef<((accepted: boolean) => void) | undefined>(undefined);
  const trigger = useRef<HTMLElement | undefined>(undefined);
  const toastTimer = useRef<number | undefined>(undefined);
  useEffect(() => {
    if (message && !dialog.current?.open) dialog.current?.showModal();
  }, [message]);
  useEffect(() => {
    const notify = (event: Event) => {
      const key = (event as CustomEvent<string>).detail;
      setToast(key);
      window.clearTimeout(toastTimer.current);
      toastTimer.current = window.setTimeout(() => setToast(''), 4300);
    };
    window.addEventListener('smartbooking:toast', notify);
    return () => { window.removeEventListener('smartbooking:toast', notify); window.clearTimeout(toastTimer.current); };
  }, []);
  function confirm(text: string) {
    if (answer.current) return Promise.resolve(false);
    trigger.current = document.activeElement instanceof HTMLElement ? document.activeElement : undefined;
    setMessage(text);
    return new Promise<boolean>((resolve) => { answer.current = resolve; });
  }
  function finish(accepted: boolean) {
    dialog.current?.close();
    const resolve = answer.current;
    answer.current = undefined;
    setMessage('');
    trigger.current?.focus();
    resolve?.(accepted);
  }
  return <Confirmation.Provider value={confirm}>
    {children}
    <dialog ref={dialog} className="confirmation card" aria-labelledby={name}
      onCancel={(event) => { event.preventDefault(); finish(false); }}>
      <h2 id={name}>{t(message || 'removeConfirm')}</h2>
      <div className="actions">
        <button type="button" className="button secondary" autoFocus onClick={() => finish(false)}>{t('cancel')}</button>
        <button type="button" className="button primary" onClick={() => finish(true)}>{t('confirm')}</button>
      </div>
    </dialog>
    <div aria-live="polite" className="toast-region">
      {toast && <div className="toast"><CheckCircle2 size={20} aria-hidden="true" /><span>{t(toast)}</span>
        <button type="button" className="icon-button" aria-label={t('close')} onClick={() => setToast('')}><X size={16} /></button>
      </div>}
    </div>
  </Confirmation.Provider>;
}
