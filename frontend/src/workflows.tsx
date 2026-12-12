import { useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api as request, WorkspaceAccess } from './workspace-client';
import type { Actor } from './workspace-client';
import { InvestigationEvidence } from './investigations';
import type { InvestigationResult } from './investigations';

export type LinkedDraft = { id: string; caseId: string; proposal: string };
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
  }; screening?: { rule: string; detail: string }[]; investigation?: { id: string } };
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

function availableActions(actor: Actor, workflow: Workflow): Action[] {
  const owner = actor.user_id === workflow.owner_id;
  if (workflow.status === 'draft' && (owner || actor.role === 'admin')) return ['submit'];
  if (actor.role === 'analyst') return [];
  if (workflow.status === 'pending_approval' && !owner) return ['approve', 'reject'];
  return workflow.status === 'approved' ? ['simulate'] : [];
}

export function Workflows({ linked }: { linked?: LinkedDraft }) {
  return <WorkspaceAccess>
    {actor => <WorkflowQueue actor={actor} linked={linked} />}
  </WorkspaceAccess>;
}

function LinkedInvestigation({ id }: { id: string }) {
  const [open, setOpen] = useState(false);
  const result = useQuery({ queryKey: ['linked-investigation', id],
    queryFn: () => request<{ result: InvestigationResult }>(`workflows/${id}/investigation`), enabled: open, retry: false });
  return <>
    <button className="secondary" aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? 'Hide investigation' : 'Review linked investigation'}
    </button>
    {open && (result.isPending ? <p role="status">Loading investigation…</p> : result.isError
      ? <p role="alert" className="notice error">{result.error.message}</p>
      : <InvestigationEvidence result={result.data.result} />)}
  </>;
}

function WorkflowQueue({ actor, linked }: { actor: Actor; linked?: LinkedDraft }) {
  const client = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [triggerFeedback, setTriggerFeedback] = useState('');
  const [nextTriggerBatch, setNextTriggerBatch] = useState<number | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [statusFilter, setStatusFilter] = useState('');
  const pendingDraft = useRef<{ signature: string; key: string } | null>(null);
  const pendingDecision = useRef<{ signature: string; key: string } | null>(null);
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

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const draft = { case_id: form.get('case_id'), template: form.get('template'), proposal: form.get('proposal'), investigation_id: linked?.id };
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
      await client.invalidateQueries({ queryKey: ['workflow-summary'] });
      await records.refetch();
    });
  }

  function screen(offset: number) {
    void perform(async () => {
      const result = await request<{ matched_items: number; workflows: { id: string }[]; next_offset: number | null }>(
        `workflow-triggers/screening?offset=${offset}`, 'POST',
      );
      setTriggerFeedback(`${offset + result.workflows.length} of ${result.matched_items} matching items processed.`);
      setNextTriggerBatch(result.next_offset);
      await records.refetch();
    });
  }

  return <>
    <p>Approved workflows run as simulations.</p>
    {error && <p role="alert" className="notice error">{error}</p>}
    <div className="workflow-tools">
    <section className="panel">
      <div className="panel-heading"><h2>Draft a proposal</h2></div>
      {templates.isError && <p role="alert" className="notice error">{templates.error.message}</p>}
      <form className="workflow-form" onSubmit={create}>
        {linked && <p className="notice">Investigation evidence attached for {linked.caseId}.</p>}
        <label>Template<select name="template" required defaultValue="">
          <option value="" disabled>Select a template</option>
          {Object.entries(templates.data ?? {}).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select></label>
        <label>Purchase-order item ID<input name="case_id" required maxLength={150} defaultValue={linked?.caseId} readOnly={!!linked} /></label>
        <label>Proposed investigation<textarea name="proposal" required maxLength={3000} rows={3} defaultValue={linked?.proposal} /></label>
        <button type="submit" className="secondary" disabled={busy || !templates.data}>Save draft</button>
      </form>
    </section>
    <section className="panel">
      <div className="panel-heading"><h2>Screening trigger</h2></div>
      <p>Create review drafts from the selected dataset’s deterministic screening findings.</p>
      <div className="workflow-actions">
        <button className="secondary" disabled={busy} onClick={() => screen(0)}>Create screening review drafts</button>
        {nextTriggerBatch !== null && <button className="secondary" disabled={busy}
          onClick={() => screen(nextTriggerBatch)}>Process next group</button>}
      </div>
      {triggerFeedback && <p role="status">{triggerFeedback}</p>}
    </section>
    </div>
    <section className="panel">
      <div className="panel-heading">
        <h2>Workflow queue</h2>
        <div className="workflow-actions queue-filters">
          <select value={statusFilter} aria-label="Filter workflow status" onChange={event => setStatusFilter(event.target.value)}>
            <option value="">All statuses</option>
            {Object.entries(statuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <button className="secondary" onClick={() => void records.refetch()} disabled={records.isFetching}>Refresh queue</button>
        </div>
      </div>
      {records.isPending && <p role="status">Loading workflows…</p>}
      {records.isError && <p role="alert" className="notice error">{records.error.message}</p>}
      {records.data?.length === 0 && <p>No workflows available.</p>}
      {!!records.data?.length && statusFilter && !records.data.some(workflow => workflow.status === statusFilter) &&
        <p>No loaded proposals match this status.</p>}
      {records.data?.filter(workflow => !statusFilter || workflow.status === statusFilter).map(workflow => <article className="workflow-record" key={workflow.id}>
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
          {workflow.evidence.investigation && <LinkedInvestigation id={workflow.id} />}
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
