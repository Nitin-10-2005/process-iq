import { useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';

type Actor = { user_id: string; role: 'analyst' | 'manager' | 'admin' };
type Workflow = {
  id: string;
  owner_id: string;
  template: string;
  case_id: string;
  proposal: string;
  status: 'draft' | 'pending_approval' | 'approved' | 'rejected' | 'simulated';
  revision: number;
  evidence: { dataset?: { provenance: string; sha256: string; profile: string }; case?: {
    event_count: number; observed_hours: number; finding_count: number;
  }; screening?: { rule: string; detail: string }[] };
};
type Action = 'submit' | 'approve' | 'reject' | 'simulate';
type HistoryRow = { actor_id: string; action: Action; created_at: string; result: { status: Workflow['status'] } };

const statuses: Record<Workflow['status'], string> = {
  draft: 'Draft',
  pending_approval: 'Pending approval',
  approved: 'Approved',
  rejected: 'Rejected',
  simulated: 'Simulated',
};

const actionNames: Record<Action, string> = {
  submit: 'Submit for approval',
  approve: 'Approve',
  reject: 'Reject',
  simulate: 'Run simulation',
};

async function request<T>(path: string, method = 'GET', body?: object): Promise<T> {
  const response = await fetch(`/api/v1/${path}`, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    const message = typeof error?.detail === 'string' ? error.detail : `Request failed (${response.status})`;
    throw new Error(message);
  }
  if (response.status === 204) return undefined as T;
  return response.json();
}

function availableActions(actor: Actor, workflow: Workflow): Action[] {
  const owner = actor.user_id === workflow.owner_id;
  if (workflow.status === 'draft' && (owner || actor.role === 'admin')) return ['submit'];
  if (actor.role === 'analyst') return [];
  if (workflow.status === 'pending_approval' && !owner) return ['approve', 'reject'];
  return workflow.status === 'approved' ? ['simulate'] : [];
}

export function Workflows() {
  const client = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [selected, setSelected] = useState<string | null>(null);
  const pendingDraft = useRef<{ signature: string; key: string } | null>(null);
  const pendingDecision = useRef<{ signature: string; key: string } | null>(null);
  const session = useQuery({ queryKey: ['workspace-session'], queryFn: () => request<Actor>('session'), retry: false });
  const actor = session.data;
  const templates = useQuery({ queryKey: ['workflow-templates'], queryFn: () => request<Record<string, string>>('workflow-templates'), enabled: !!actor });
  const records = useQuery({ queryKey: ['workflows', actor?.user_id], queryFn: () => request<Workflow[]>('workflows'), enabled: !!actor });
  const history = useQuery({
    queryKey: ['workflow-history', actor?.user_id, selected],
    queryFn: () => request<HistoryRow[]>(`workflows/${selected}/history`),
    enabled: !!actor && !!selected,
  });

  async function perform(operation: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await operation();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Request failed');
    } finally {
      setBusy(false);
    }
  }

  function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void perform(async () => {
      const next = await request<Actor>('session', 'POST', { email: form.get('email'), password: form.get('password') });
      client.setQueryData(['workspace-session'], next);
      await client.invalidateQueries({ queryKey: ['analytics'] });
    });
  }

  function signOut() {
    void perform(async () => {
      await request('session', 'DELETE');
      setSelected(null);
      pendingDraft.current = null;
      pendingDecision.current = null;
      for (const name of ['workspace-session', 'workflows', 'workflow-history', 'case', 'cases', 'analytics']) {
        await client.resetQueries({ queryKey: [name] });
      }
    });
  }

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const draft = { case_id: form.get('case_id'), template: form.get('template'), proposal: form.get('proposal') };
    const signature = JSON.stringify(draft);
    if (pendingDraft.current?.signature !== signature) {
      pendingDraft.current = { signature, key: crypto.randomUUID() };
    }
    const idempotency_key = pendingDraft.current.key;
    void perform(async () => {
      await request('workflows', 'POST', { ...draft, idempotency_key });
      pendingDraft.current = null;
      formElement.reset();
      await records.refetch();
    });
  }

  function decide(workflow: Workflow, action: Action) {
    const signature = `${workflow.id}:${workflow.revision}:${action}`;
    if (pendingDecision.current?.signature !== signature) {
      pendingDecision.current = { signature, key: crypto.randomUUID() };
    }
    const idempotency_key = pendingDecision.current.key;
    void perform(async () => {
      await request(`workflows/${workflow.id}/decisions`, 'POST', {
        action, revision: workflow.revision, idempotency_key,
      });
      pendingDecision.current = null;
      await client.invalidateQueries({ queryKey: ['workflow-history'] });
      await records.refetch();
    });
  }

  if (session.isPending) return <p role="status" className="notice">Checking session…</p>;
  if (!actor) return <section className="panel">
    <div className="panel-heading"><h2>Sign in to review workflows</h2></div>
    <form className="workflow-form" onSubmit={signIn}>
      <label>Email<input name="email" type="email" autoComplete="username" required maxLength={254} /></label>
      <label>Password<input name="password" type="password" autoComplete="current-password" required maxLength={256} /></label>
      <button type="submit" className="secondary" disabled={busy}>Sign in</button>
    </form>
    {(error || session.error?.message) && <p role="alert" className="notice error">{error || session.error?.message}</p>}
  </section>;

  return <>
    <div className="workflow-toolbar">
      <p>Signed in as {actor.role}. Approved workflows run as simulations.</p>
      <button className="secondary" onClick={signOut} disabled={busy}>Sign out</button>
    </div>
    {error && <p role="alert" className="notice error">{error}</p>}
    <section className="panel">
      <div className="panel-heading"><h2>Draft a proposal</h2></div>
      {templates.isError && <p role="alert" className="notice error">{templates.error.message}</p>}
      <form className="workflow-form" onSubmit={create}>
        <label>Template<select name="template" required defaultValue="">
          <option value="" disabled>Select a template</option>
          {Object.entries(templates.data ?? {}).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select></label>
        <label>Purchase-order item ID<input name="case_id" required maxLength={150} /></label>
        <label>Proposed investigation<textarea name="proposal" required maxLength={3000} rows={3} /></label>
        <button type="submit" className="secondary" disabled={busy || !templates.data}>Save draft</button>
      </form>
    </section>
    <section className="panel">
      <div className="panel-heading">
        <h2>Workflow queue</h2>
        <button className="secondary" onClick={() => void records.refetch()} disabled={records.isFetching}>Refresh queue</button>
      </div>
      {records.isPending && <p role="status">Loading workflows…</p>}
      {records.isError && <p role="alert" className="notice error">{records.error.message}</p>}
      {records.data?.length === 0 && <p>No workflows available.</p>}
      {records.data?.map(workflow => <article className="workflow-record" key={workflow.id}>
        <div className="workflow-toolbar">
          <h3>{workflow.case_id} · {templates.data?.[workflow.template] ?? workflow.template}</h3>
          <span className="tag">{statuses[workflow.status]}</span>
        </div>
        <p>{workflow.proposal}</p>
        <details>
          <summary>Frozen item evidence</summary>
          {workflow.evidence.dataset && <p>
            {workflow.evidence.dataset.provenance === 'synthetic' ? 'Synthetic fixture' : 'BPI 2019'} · {workflow.evidence.dataset.profile}
          </p>}
          {workflow.evidence.case ? <p>
            {workflow.evidence.case.event_count} events · {workflow.evidence.case.observed_hours}h observed span · {workflow.evidence.case.finding_count} screening findings
          </p> : <p>No item summary was saved with this proposal.</p>}
          {workflow.evidence.screening?.map((finding, index) => <p key={index}>{finding.detail}</p>)}
        </details>
        <div className="workflow-actions">
          {availableActions(actor, workflow).map(action => <button className="secondary" key={action} disabled={busy}
            onClick={() => decide(workflow, action)}>{actionNames[action]}</button>)}
          <button className="secondary" aria-expanded={selected === workflow.id}
            onClick={() => setSelected(selected === workflow.id ? null : workflow.id)}>
            {selected === workflow.id ? 'Hide history' : 'View history'}
          </button>
        </div>
        {selected === workflow.id && <>
          {history.isPending && <p role="status">Loading history…</p>}
          {history.isError && <p role="alert" className="notice error">{history.error.message}</p>}
          {history.data?.length === 0 && <p>No decisions recorded.</p>}
          {!!history.data?.length && <ol>{history.data.map((entry, index) => <li key={index}>
            {statuses[entry.result.status]} · <time dateTime={entry.created_at}>{new Date(entry.created_at).toLocaleString()}</time>
          </li>)}</ol>}
        </>}
      </article>)}
    </section>
  </>;
}
