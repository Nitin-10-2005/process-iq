import { useState } from 'react';
import type { FormEvent, ReactNode } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';

export type Actor = { user_id: string; role: 'analyst' | 'manager' | 'admin' };

export async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, init);
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(typeof error?.detail === 'string' ? error.detail : `Request failed (${response.status})`);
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

export function WorkspaceAccess({ children, title = 'Sign in to access the workspace' }: {
  children: (actor: Actor) => ReactNode; title?: string;
}) {
  const client = useQueryClient();
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const session = useQuery({ queryKey: ['workspace-session'], queryFn: () => api<Actor>('session'), retry: false });
  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError('');
    try {
      const actor = await api<Actor>('session', 'POST', { email: form.get('email'), password: form.get('password') });
      client.setQueryData(['workspace-session'], actor);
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
      await api('session', 'DELETE');
      await client.cancelQueries();
      client.clear();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Sign-out failed');
    } finally {
      setPending(false);
    }
  }

  if (session.isPending && !session.data) return <p className="notice" role="status">Checking session…</p>;
  if (!session.data) return <section className="panel">
    <div className="panel-heading"><h2>{title}</h2></div>
    <form className="workflow-form" onSubmit={signIn}>
      <label>Email<input name="email" type="email" autoComplete="username" required maxLength={254} /></label>
      <label>Password<input name="password" type="password" autoComplete="current-password" required maxLength={256} /></label>
      <button className="secondary" type="submit" disabled={pending}>Sign in</button>
    </form>
    {(error || session.error?.message) && <p className="notice error" role="alert">{error || session.error?.message}</p>}
  </section>;

  return <>
    <div className="workspace-session">
      <span className="tag">Signed in as {session.data.role}</span>
      <button className="secondary" onClick={() => void signOut()} disabled={pending}>Sign out</button>
    </div>
    {error && <p className="notice error" role="alert">{error}</p>}
    <div className="workspace-private" key={session.data.user_id}>{children(session.data)}</div>
  </>;
}
