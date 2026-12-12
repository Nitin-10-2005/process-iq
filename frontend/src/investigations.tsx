import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api, WorkspaceAccess } from './workspace-client';
import type { LinkedDraft } from './workflows';

export type Passage = { citation: string; title: string; heading: string; content: string; version: number };
type Evidence = { evidence_id: string; tool: string; arguments: { case_id?: string }; output: unknown };
export type InvestigationResult = {
  findings: { summary: string; evidence_ids: string[] }[];
  abstained: boolean; limitation: string; proposed_action: string;
  evidence: Evidence[]; provider: string; graph_version: string;
};
type Run = {
  id: string; question: string; status: string; attempt: number; error: string | null;
  config: { mode: string }; result: InvestigationResult | null; evidence_unavailable?: boolean;
};
type Trace = { id: number; kind: string; created_at: string; payload: {
  stage?: string; tool?: string; model?: string; latency_ms?: number; input_tokens?: number;
  output_tokens?: number; done_reason?: string; attempt?: number; error?: string; reason?: string;
} };
const terminal = new Set(['completed', 'cancelled', 'failed']);

export function Citation({ citation, label }: { citation: string; label?: string }) {
  const [open, setOpen] = useState(false);
  const passage = useQuery({ queryKey: ['citation', citation],
    queryFn: () => api<Passage>(`knowledge/citations/${encodeURIComponent(citation)}`), enabled: open, retry: false });
  return <div className="citation">
    <button className="text-button" aria-expanded={open} onClick={() => setOpen(!open)}>
      {open ? 'Hide source' : label ?? 'Inspect cited passage'}
    </button>
    {open && (passage.isPending ? <p role="status">Loading passage…</p> : passage.isError
      ? <p role="alert">{passage.error.message}</p>
      : <blockquote><strong>{passage.data.heading} · version {passage.data.version}</strong>
        <p>{passage.data.content}</p><small>{passage.data.citation}</small></blockquote>)}
  </div>;
}

export function InvestigationEvidence({ result }: { result: InvestigationResult }) {
  return <div className="investigation-evidence">
    <p className="tag">{result.provider === 'ollama' ? 'Native Ollama' : result.provider} · {result.graph_version}</p>
    {result.abstained && <p className="notice">Investigation abstained.</p>}
    {result.findings.length > 0 && <ul className="finding-list">{result.findings.map((finding, index) =>
      <li key={index}>{finding.summary}<div className="evidence-links">
        {finding.evidence_ids.map(id => <a key={id} href={`#${id}`}>{id}</a>)}
      </div></li>)}</ul>}
    {result.limitation && <p>{result.limitation}</p>}
    {result.proposed_action && <p><strong>Proposed review</strong> {result.proposed_action}</p>}
    {result.evidence.map(entry => <section className="evidence-entry" id={entry.evidence_id} key={entry.evidence_id}>
      <h3>{entry.evidence_id} · {entry.tool.replaceAll('_', ' ')}</h3>
      {entry.tool === 'search_documents' || entry.tool === 'inspect_citation'
        ? (Array.isArray(entry.output) ? entry.output : [entry.output]).map((passage: Passage) =>
          <Citation key={passage.citation} citation={passage.citation} label={`${passage.title} · ${passage.heading}`} />)
        : <details><summary>View deterministic tool output</summary><pre>{JSON.stringify(entry.output, null, 2)}</pre></details>}
    </section>)}
  </div>;
}

function TraceList({ events }: { events: Trace[] }) {
  return <ol className="run-trace" aria-label="Execution events">
    {events.map(event => <li key={event.id}>
      <span className="trace-marker" />
      <div><strong>{(event.payload.tool ?? event.kind).replaceAll('_', ' ')}</strong>
        <p>{[event.payload.stage, event.payload.model,
          event.payload.latency_ms === undefined ? undefined : `${event.payload.latency_ms} ms`,
          event.payload.input_tokens == null ? undefined : `${event.payload.input_tokens} in / ${event.payload.output_tokens} out`,
          event.payload.done_reason, event.payload.reason, event.payload.error].filter(Boolean).join(' · ')}</p>
      </div><time dateTime={event.created_at}>{new Date(event.created_at).toLocaleTimeString()}</time>
    </li>)}
  </ol>;
}

export function Investigations({ operations, starter, onDraft }: {
  operations?: boolean; starter?: string; onDraft: (draft: LinkedDraft) => void;
}) {
  return <WorkspaceAccess>{actor => <InvestigationWorkspace
    key={actor.user_id} owner={actor.user_id} operations={operations} starter={starter} onDraft={onDraft}
  />}</WorkspaceAccess>;
}

function InvestigationWorkspace({ owner, operations, starter, onDraft }: {
  owner: string; operations?: boolean; starter?: string; onDraft: (draft: LinkedDraft) => void;
}) {
  const client = useQueryClient();
  const [selected, select] = useState('');
  const [events, setEvents] = useState<Trace[]>([]);
  const [stream, setStream] = useState('idle');
  const [generation, restartStream] = useState(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const pending = useRef<{ body: string; key: string } | undefined>(undefined);
  const listing = useQuery({ queryKey: ['investigations', owner], queryFn: () => api<Run[]>('investigations') });
  const selectedId = selected || (operations ? listing.data?.[0]?.id : undefined);
  const detail = useQuery({ queryKey: ['investigation', owner, selectedId],
    queryFn: () => api<Run>(`investigations/${selectedId}`), enabled: !!selectedId, retry: false });

  useEffect(() => {
    if (!selectedId) return;
    let live = true;
    setEvents([]);
    setStream('connecting');
    const source = new EventSource(`/api/v1/investigations/${selectedId}/events`);
    source.onopen = () => { if (live) setStream('connected'); };
    source.addEventListener('settled', () => {
      if (live) setStream('finished');
      source.close();
    });
    source.onmessage = message => {
      if (!live) return;
      const event: Trace = JSON.parse(message.data);
      setEvents(previous => previous.some(item => item.id === event.id) ? previous : [...previous, event]);
      if (terminal.has(event.kind) || event.kind === 'running' || event.kind === 'queued') {
        void client.invalidateQueries({ queryKey: ['investigation', owner, selectedId] });
        void client.invalidateQueries({ queryKey: ['investigations', owner] });
      }
    };
    source.onerror = () => { if (live) setStream('reconnecting'); };
    return () => { live = false; source.close(); };
  }, [client, owner, selectedId, generation]);

  async function perform(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'Request failed');
    } finally {
      setBusy(false);
    }
  }

  function start(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const draft = { question: form.get('question'), mode: form.get('mode') };
    const body = JSON.stringify(draft);
    if (pending.current?.body !== body) pending.current = { body, key: crypto.randomUUID() };
    const key = pending.current.key;
    void perform(async () => {
      const run = await api<Run>('investigations', 'POST', { ...draft, idempotency_key: key });
      pending.current = undefined;
      select(run.id);
      await listing.refetch();
    });
  }

  function command(action: 'cancel' | 'retry') {
    void perform(async () => {
      await api(`investigations/${selectedId}/${action}`, 'POST');
      if (action === 'retry') restartStream(current => current + 1);
      await Promise.all([detail.refetch(), listing.refetch()]);
    });
  }

  const run = detail.data;
  const caseId = run?.result?.evidence.find(entry =>
    ['case_timeline', 'compliance_checks'].includes(entry.tool))?.arguments.case_id;
  return <>
    {error && <p className="notice error" role="alert">{error}</p>}
    {!operations && <section className="panel">
      <div className="panel-heading"><h2>New investigation</h2><span className="tag">Native Ollama</span></div>
      <form className="workflow-form" onSubmit={start}>
        <label>Investigation question<textarea name="question" rows={3} maxLength={1000} defaultValue={starter} required /></label>
        <label>Evidence to collect<select name="mode" defaultValue="combined">
          <option value="combined">Item analytics and fictional policy</option>
          <option value="analytics">Item analytics</option>
          <option value="policy">Fictional policy search</option>
        </select></label>
        <button type="submit" className="secondary" disabled={busy}>Start investigation</button>
      </form>
    </section>}
    <div className="grid investigation-grid">
      <section className="panel">
        <div className="panel-heading"><h2>{operations ? 'Run history' : 'Investigations'}</h2>
          <button className="secondary" onClick={() => void listing.refetch()} disabled={listing.isFetching}>Refresh</button></div>
        {listing.isError && <p className="notice error" role="alert">{listing.error.message}</p>}
        {listing.data?.length === 0 && <p>No investigations yet.</p>}
        <div className="run-list">{listing.data?.map(item => <button key={item.id}
          className={selectedId === item.id ? 'run-row selected' : 'run-row'}
          aria-pressed={selectedId === item.id} onClick={() => select(item.id)}>
          <span>{item.question}</span><span className="tag">{item.status}</span>
        </button>)}</div>
      </section>
      {selectedId && <section className="panel">
        <div className="panel-heading"><h2>{operations ? 'Execution trace' : 'Evidence and findings'}</h2>
          <span className="tag" role="status">{run?.status ?? stream}</span></div>
        {detail.isError && <p className="notice error" role="alert">{detail.error.message}</p>}
        {run?.error && <p className="notice error" role="alert">{run.error}</p>}
        {run?.evidence_unavailable && <p className="notice">Evidence access changed after the investigation.</p>}
        {run && <div className="workflow-actions">
          {['queued', 'running'].includes(run.status) && <button className="secondary" onClick={() => command('cancel')} disabled={busy}>Cancel run</button>}
          {['failed', 'cancelled'].includes(run.status) && run.attempt < 3 && <button className="secondary" onClick={() => command('retry')} disabled={busy}>Retry run</button>}
          {!operations && run.result && !run.result.abstained && caseId && <button className="secondary"
            onClick={() => onDraft({ id: run.id, caseId, proposal: run.result!.proposed_action })}
          >Draft a workflow</button>}
        </div>}
        {(!operations && run?.result) && <InvestigationEvidence result={run.result} />}
        {events.length > 0 && (operations ? <TraceList events={events} /> :
          <details open={!run || !terminal.has(run.status)}><summary>Execution trace</summary><TraceList events={events} /></details>)}
      </section>}
    </div>
  </>;
}
