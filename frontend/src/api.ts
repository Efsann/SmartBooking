import { useCallback, useEffect, useState } from 'react';

export class ApiError extends Error {}

export async function api<T>(path: string, method = 'GET', payload?: unknown, signal?: AbortSignal): Promise<T> {
  let response: Response;
  const media = payload instanceof Blob ? payload : null;
  try {
    response = await fetch('/api' + path, {
      method, signal, credentials: 'same-origin', cache: 'no-store',
      headers: payload === undefined ? undefined : { 'Content-Type': media?.type || 'application/json' },
      body: payload === undefined ? undefined : media ?? JSON.stringify(payload),
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError('network_error');
  }
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    if (response.status === 401) window.dispatchEvent(new Event('smartbooking:unauthorized'));
    throw new ApiError(typeof body?.detail === 'string' ? body.detail : 'error');
  }
  return response.json();
}

export type Remote<T> = { data?: T; error?: string; loading: boolean; refresh: () => void };

export function useRemote<T>(path: string | null, version = 0, poll = 0): Remote<T> {
  const [state, setState] = useState<{ path: string | null; data?: T; error?: string }>({ path: null });
  const [attempt, setAttempt] = useState(0);
  const refresh = useCallback(() => setAttempt((count) => count + 1), []);
  useEffect(() => {
    if (!path) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function read() {
      try {
        const data = await api<T>(path!, 'GET', undefined, controller.signal);
        if (!controller.signal.aborted) setState({ path, data });
      } catch (error) {
        if (!controller.signal.aborted) {
          setState((previous) => ({ path, data: previous.path === path ? previous.data : undefined,
            error: errorCode(error) }));
        }
      } finally {
        if (poll && !controller.signal.aborted) timer = setTimeout(read, poll);
      }
    }
    void read();
    return () => { controller.abort(); clearTimeout(timer); };
  }, [path, version, poll, attempt]);
  const matches = state.path === path;
  return { data: matches ? state.data : undefined, error: matches ? state.error : undefined,
    loading: Boolean(path) && !matches, refresh };
}

export function errorCode(error: unknown) {
  return error instanceof ApiError ? error.message : 'error';
}

export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function act<T>(operation: () => Promise<T>, success: (data: T) => void, toast?: string) {
    setBusy(true);
    setError('');
    try {
      success(await operation());
      if (toast) window.dispatchEvent(new CustomEvent('smartbooking:toast', { detail: toast }));
    }
    catch (failure) { setError(errorCode(failure)); }
    finally { setBusy(false); }
  }
  return { act, busy, error, setError };
}

export function query(values: Record<string, string | number>) {
  return new URLSearchParams(Object.entries(values).map(([key, value]) => [key, String(value)])).toString();
}
