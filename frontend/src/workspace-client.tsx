import { createContext, useContext, useEffect, useState } from 'react';
import type { FormEvent, ReactNode } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Layers3 } from 'lucide-react';

export type Actor = { user_id: string; role: 'analyst' | 'manager' | 'admin' };
const Session = createContext<Actor | null>(null);
const sessionKey = ['workspace-session'];
const sessionExpired = 'processiq-session-expired';

class RequestError extends Error {
  constructor(message: string, readonly status: number) { super(message); }
}

export async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, init);
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    if (response.status === 401 && path !== 'session') window.dispatchEvent(new Event(sessionExpired));
    throw new RequestError(typeof error?.detail === 'string' ? error.detail : `Request failed (${response.status})`, response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

export function api<T>(path: string, method = 'GET', body?: object): Promise<T> {
  return call<T>(path, {
    method, headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
}

export function WorkspaceGate({ children, title = 'Sign in to access the workspace', onBack }: {
  children: (account: ReactNode, error: string) => ReactNode; title?: string; onBack: () => void;
}) {
  const client = useQueryClient();
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const session = useQuery({ queryKey: sessionKey, retry: false, queryFn: async () => {
    try {
      return await api<Actor>('session');
    } catch (failure) {
      if (failure instanceof RequestError && failure.status === 401) return null;
      throw failure;
    }
  } });
  useEffect(() => {
    function expire() {
      client.setQueryData(sessionKey, null);
      void client.cancelQueries({ predicate: query => query.queryKey[0] !== sessionKey[0] });
      client.removeQueries({ predicate: query => query.queryKey[0] !== sessionKey[0] });
    }
    window.addEventListener(sessionExpired, expire);
    return () => window.removeEventListener(sessionExpired, expire);
  }, [client]);
  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError('');
    try {
      const actor = await api<Actor>('session', 'POST', { email: form.get('email'), password: form.get('password') });
      client.setQueryData(sessionKey, actor);
      void client.invalidateQueries({ queryKey: ['analytics'] });
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Sign-in failed');
    } finally {
      setPending(false);
    }
  }

  async function signOut() {
    setPending(true);
    setError('');
    try {
      try {
        await api('session', 'DELETE');
      } catch (failure) {
        if (!(failure instanceof RequestError && failure.status === 401)) throw failure;
      }
      await client.cancelQueries();
      client.setQueryData(sessionKey, null);
      client.removeQueries({ predicate: query => query.queryKey[0] !== sessionKey[0] });
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Sign-out failed');
    } finally {
      setPending(false);
    }
  }

  if (!session.data) return <main className="auth-page"><section className="auth-card">
    <div className="brand"><span className="brand-mark"><Layers3 size={20}/></span>ProcessIQ</div>
    {session.isPending ? <p role="status">Checking session…</p> : session.isError ? <>
      <h1>Workspace unavailable</h1><p role="alert">{session.error.message}</p>
      <button className="secondary" onClick={() => void session.refetch()}>Check again</button>
    </> : <>
    <h1>{title}</h1>
    <form className="workflow-form" onSubmit={signIn}>
      <label>Email<input name="email" type="email" autoComplete="username" required maxLength={254} /></label>
      <label>Password<input name="password" type="password" autoComplete="current-password" required maxLength={256} /></label>
      <button className="secondary" type="submit" disabled={pending}>Sign in</button>
    </form>
    {error && <p className="notice error" role="alert">{error}</p>}
    </>}
    <button className="text-button" onClick={onBack}>Back to Command Center</button>
  </section></main>;

  return <Session.Provider value={session.data}>
    {children(<div className="workspace-session">
      <span className="tag">Signed in as {session.data.role}</span>
      <button className="secondary" onClick={() => void signOut()} disabled={pending}>Sign out</button>
    </div>, error)}
  </Session.Provider>;
}

export function WorkspaceAccess({ children }: { children: (actor: Actor) => ReactNode }) {
  const actor = useContext(Session);
  return actor ? children(actor) : null;
}
