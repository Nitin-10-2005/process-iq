import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowUp, ChevronRight, CircleAlert, ClipboardList, FileText, Plus, Radio, ScanLine } from 'lucide-react';
import { api, WorkspaceAccess } from './workspace-client';
import type { LinkedDraft } from './workflows';

export type Passage = { citation: string; title: string; heading: string; content: string; version: number };
type Evidence = { evidence_id: string; tool: string; arguments: { case_id?: string }; output: unknown;
  selection_origin?: string; retrieval_expansion?: string[] };
export type InvestigationResult = {
  findings: { summary: string; evidence_ids: string[]; citations?: string[] }[];
  abstained: boolean; limitation: string; proposed_action: string;
  evidence: Evidence[]; provider: string; graph_version: string;
  decision_origin?: string; scope?: string; partial?: boolean; diagnostic?: string;
};
type Run = {
  id: string; question: string; status: string; attempt: number; error: string | null;
  config: { mode: string; parent_investigation_id?: string }; result: InvestigationResult | null; evidence_unavailable?: boolean;
};
type Trace = { id: number; kind: string; created_at: string; payload: {
  stage?: string; tool?: string; model?: string; latency_ms?: number; input_tokens?: number;
  output_tokens?: number; done_reason?: string; attempt?: number; error?: string; reason?: string;
  scope?: string; selection_origin?: string; selection_protocol?: string;
} };
const terminal = new Set(['completed', 'cancelled', 'failed']);
const suggestions = [
  'Which three procurement transitions have the longest average gap?',
  'Are there repeated invoice corrections in the recorded transactions?',
  'What do the fictional policies say about invoice verification and approvals?',
];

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

function Findings({ result, reveal }: { result: InvestigationResult; reveal?: (id: string) => void }) {
  return <>
    {result.partial && <p className="notice"><strong>Partial result</strong> · Collected evidence is available below.</p>}
    {result.abstained && !result.partial && <p className="notice">Investigation abstained.</p>}
    {result.findings.length > 0 && <ul className="finding-list">{result.findings.map((finding, index) =>
      <li key={index}>{finding.summary}<div className="evidence-links">
        {finding.evidence_ids.map(id => <a key={id} href={`#${id}`} onClick={event => {
          if (reveal) { event.preventDefault(); reveal(id); }
        }}>{id}</a>)}
      </div>{finding.citations?.map(citation => <Citation key={citation} citation={citation}/>)}</li>)}</ul>}
    {result.limitation && <p>{result.limitation}</p>}
    {result.proposed_action && <p><strong>Proposed review</strong> {result.proposed_action}</p>}
  </>;
}

type Transition = { source: string; target: string; mean_hours: number; count: number };
type Transaction = { case_id: string; events: { activity: string; timestamp: string }[] };
function EvidenceEntry({ entry }: { entry: Evidence }) {
  const policy = entry.tool === 'search_documents' || entry.tool === 'inspect_citation';
  const timeline = entry.tool === 'case_timeline' ? entry.output as Transaction : null;
  const ranking = entry.tool === 'process_diagnostics' && Array.isArray(entry.output)
    && entry.output.every(row => typeof row.mean_hours === 'number') ? entry.output as Transition[] : [];
  return <section className="evidence-entry" id={entry.evidence_id} tabIndex={-1}>
    <h3>{entry.evidence_id} · {entry.tool.replaceAll('_', ' ')}</h3>
    <p className="evidence-provenance">{policy ? 'Fictional policy · versioned source' : 'Recorded data · deterministic calculation'}</p>
    {policy && (Array.isArray(entry.output) ? entry.output : [entry.output]).map((passage: Passage) =>
      <Citation key={passage.citation} citation={passage.citation} label={`${passage.title} · ${passage.heading}`} />)}
    {timeline && <details><summary>Recorded events for {timeline.case_id}</summary><ol className="evidence-timeline">
      {timeline.events.map((event, index) => <li key={index}><strong>{event.activity}</strong>
        <time dateTime={event.timestamp}>{new Date(event.timestamp).toLocaleString()}</time></li>)}
    </ol></details>}
    {ranking.length > 0 && <ol className="ranked-transition" aria-label="Mean transition gaps">
      {ranking.map(row => <li key={`${row.source}|${row.target}`}>
        <span>{row.source} <ChevronRight size={12}/> {row.target}</span>
        <meter min={0} max={Math.max(1, ...ranking.map(item => item.mean_hours))} value={row.mean_hours}
          aria-label={`Mean gap for ${row.source} to ${row.target}`}/>
        <small>{row.mean_hours} h mean · {row.count} transitions</small>
      </li>)}
    </ol>}
    <details><summary>Tool inputs and {policy ? 'retrieval metadata' : 'output'}</summary>
      <dl className="evidence-input"><dt>Selection</dt><dd>{entry.selection_origin?.replaceAll('_', ' ') ?? 'Recorded run'}</dd></dl>
      <pre>{JSON.stringify(policy ? { arguments: entry.arguments, retrieval_expansion: entry.retrieval_expansion } : {
        arguments: entry.arguments, output: entry.output,
      }, null, 2)}</pre>
    </details>
  </section>;
}

export function InvestigationEvidence({ result }: { result: InvestigationResult }) {
  return <div className="investigation-evidence">
    <Findings result={result}/>
    {result.evidence.map(entry => <EvidenceEntry entry={entry} key={entry.evidence_id}/>)}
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
          event.payload.done_reason, event.payload.reason, event.payload.error, event.payload.scope,
          (event.payload.selection_origin ?? event.payload.selection_protocol)?.replaceAll('_', ' ')].filter(Boolean).join(' · ')}</p>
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
  const [selected, select] = useState(() => operations ? '' : new URLSearchParams(location.search).get('run') ?? '');
  const [events, setEvents] = useState<Trace[]>([]);
  const [stream, setStream] = useState('idle');
  const [generation, restartStream] = useState(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [question, setQuestion] = useState(starter ?? '');
  const [mode, setMode] = useState('auto');
  const [parent, setParent] = useState<string>();
  const [sourcesOpen, setSourcesOpen] = useState(true);
  const composer = useRef<HTMLTextAreaElement>(null);
  const pending = useRef<{ body: string; key: string } | undefined>(undefined);
  const listing = useQuery({ queryKey: ['investigations', owner], queryFn: () => api<Run[]>('investigations') });
  const selectedId = selected || (operations ? listing.data?.[0]?.id : undefined);
  const detail = useQuery({ queryKey: ['investigation', owner, selectedId],
    queryFn: () => api<Run>(`investigations/${selectedId}`), enabled: !!selectedId, retry: false,
    refetchInterval: query => query.state.data && !terminal.has(query.state.data.status) ? 3500 : false });
  const linked = useQuery({ queryKey: ['investigation-workflows', owner, selectedId],
    queryFn: () => api<{ id: string; status: string }[]>(`investigations/${selectedId}/workflows`),
    enabled: !operations && detail.data?.status === 'completed' && !detail.data.result?.abstained,
  });

  useEffect(() => {
    if (operations) return;
    const url = new URL(location.href);
    if (selected) url.searchParams.set('run', selected);
    else url.searchParams.delete('run');
    window.history.replaceState(null, '', url);
  }, [operations, selected]);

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
    const draft = { question: form.get('question'), mode: form.get('mode'), parent_investigation_id: parent };
    const body = JSON.stringify(draft);
    if (pending.current?.body !== body) pending.current = { body, key: crypto.randomUUID() };
    const key = pending.current.key;
    void perform(async () => {
      const run = await api<Run>('investigations', 'POST', { ...draft, idempotency_key: key });
      pending.current = undefined;
      select(run.id);
      setParent(undefined);
      setQuestion('');
      setSourcesOpen(true);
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
  const active = run && ['queued', 'running'].includes(run.status);
  const sources = run?.result?.evidence ?? [];
  function compose(text = '') {
    setQuestion(text);
    composer.current?.focus();
  }

  const history = <section className="panel run-history">
        <div className="panel-heading"><h2>{operations ? 'Run history' : 'Investigations'}</h2>
          {operations ? <button className="secondary" onClick={() => void listing.refetch()} disabled={listing.isFetching}>Refresh</button> :
            <button className="icon-button" aria-label="New investigation" onClick={() => {
              select(''); setParent(undefined); setMode('auto'); compose();
            }}><Plus size={16}/></button>}</div>
        {listing.isError && <p className="notice error" role="alert">{listing.error.message}</p>}
        {listing.isPending && <p role="status">Loading history…</p>}
        {listing.data?.length === 0 && <p>No investigations yet.</p>}
        <div className="run-list">{listing.data?.map(item => <button key={item.id}
          className={selectedId === item.id ? 'run-row selected' : 'run-row'}
          aria-pressed={selectedId === item.id} onClick={() => { select(item.id); setParent(undefined); }}>
          <span>{item.question}</span><span className="tag">{item.status}</span>
        </button>)}</div>
      </section>;
  const controls = run && <div className="workflow-actions">
    {active && <button className="secondary" onClick={() => command('cancel')} disabled={busy}>Cancel run</button>}
    {['failed', 'cancelled'].includes(run.status) && run.attempt < 3 &&
      <button className="secondary" onClick={() => command('retry')} disabled={busy}>Retry run</button>}
    {!operations && run.result && !run.result.abstained && !run.result.partial && caseId && run.result.proposed_action &&
      <button className="secondary" onClick={() => onDraft({
        id: run.id, caseId, proposal: run.result!.proposed_action,
      })}><ClipboardList size={15}/>Draft a workflow</button>}
    {!operations && !active && caseId && <button className="text-button"
      onClick={() => { setParent(run.id); compose(`Show the recorded event history for ${caseId} and cite the fictional invoice policy.`); }}>
      Investigate this item further
    </button>}
  </div>;
  const diagnostics = <>
    {detail.isError && <p className="notice error" role="alert">{detail.error.message}</p>}
    {run?.error && <div className="notice error" role="alert"><p><CircleAlert size={16}/> This run ended before it could return findings.</p>
      <details><summary>Technical details</summary><p>{run.error}</p></details></div>}
    {run?.evidence_unavailable && <p className="notice">Evidence access changed after the investigation.</p>}
    {stream === 'reconnecting' && !terminal.has(run?.status ?? '') &&
      <p className="notice" role="status">Reconnecting to live activity…</p>}
  </>;
  if (operations) return <div className="grid investigation-grid operations-workspace">
    {history}
    {selectedId && <section className="panel">
      <div className="panel-heading"><h2>Execution trace</h2><span className="tag" role="status">{run?.status ?? stream}</span></div>
      {error && <p className="notice error" role="alert">{error}</p>}
      {diagnostics}
      {run && <>
        <p>{run.question}</p>
        <p className="trace-meta">Attempt {run.attempt} · {run.config.mode} · {run.result?.graph_version ?? 'Graph version recorded in trace'}</p>
      </>}
      {controls}
      <TraceList events={events}/>
      {sources.length > 0 && <details><summary>Tool inputs and results</summary>{sources.map(entry =>
        <EvidenceEntry entry={entry} key={entry.evidence_id}/>)}</details>}
    </section>}
  </div>;

  return <div className="investigator">
    {history}
    <section className="panel conversation">
      <div className="panel-heading conversation-heading"><h2>{selectedId ? 'Evidence and findings' : 'New investigation'}</h2>
        {selectedId && <span className={active ? 'tag live-tag' : 'tag'} role="status">
          {active && <Radio size={12}/>} {run?.status ?? stream}
        </span>}
      </div>
      <div className="conversation-content">
        {selectedId ? <>
          {run?.config.parent_investigation_id && <button className="text-button"
            onClick={() => select(run.config.parent_investigation_id!)}>Open previous investigation</button>}
          {run && <div className="question-message"><span>Your question</span><p>{run.question}</p></div>}
          {diagnostics}
          {events.length > 0 && <details open={!!active} className="live-trace">
            <summary>{active ? 'Live execution activity' : 'Execution trace'}</summary><TraceList events={events}/>
          </details>}
          {run?.result && <section className="conversation-answer">
            <div className="answer-label">{run.result.decision_origin === 'model' ? 'Model interpretation' : 'Evidence assessment'}</div>
            <Findings result={run.result} reveal={id => {
              setSourcesOpen(true);
              requestAnimationFrame(() => document.getElementById(id)?.focus());
            }}/>
          </section>}
          {controls}
          {!!linked.data?.length && <div className="proposal-status"><strong>Linked proposals</strong>
            {linked.data.map(item => <a key={item.id} href="/?view=workflow">{item.status.replaceAll('_', ' ')}</a>)}
          </div>}
        </> : <div className="investigation-starters">
          <span className="analyst-icon"><ScanLine size={21}/></span>
          <h3>What would you like to investigate?</h3>
          <p>Explore recorded transactions, process gaps and fictional procurement policies.</p>
          <ul>{suggestions.map(prompt => <li key={prompt}><button type="button" onClick={() => compose(prompt)}>
            <span>{prompt}</span><ChevronRight size={15}/>
          </button></li>)}</ul>
        </div>}
      </div>
      {error && <p className="notice error" role="alert">{error}</p>}
      <form className="investigation-composer" onSubmit={start}>
        {parent && <div className="composer-followup"><span>Follow-up on this investigation</span>
          <button className="text-button" type="button" onClick={() => setParent(undefined)}>Remove link</button></div>}
        <label className="sr-only" htmlFor="investigation-question">Investigation question</label>
        <textarea id="investigation-question" ref={composer} name="question" rows={2} maxLength={1000}
          value={question} onChange={event => setQuestion(event.target.value)} required
          placeholder={selectedId ? 'Ask another question…' : 'Ask about your procurement process…'}/>
        <div className="composer-controls">
          <details><summary>Advanced settings</summary>
            <label>Evidence to collect<select name="mode" value={mode} onChange={event => setMode(event.target.value)}>
              <option value="auto">Automatic</option>
              <option value="combined">Item analytics and fictional policy</option>
              <option value="analytics">Item analytics</option>
              <option value="policy">Fictional policy search</option>
            </select></label>
          </details>
          <button type="submit" className="primary-button" disabled={busy || !question.trim()}>
            <ArrowUp size={16}/> Start investigation
          </button>
        </div>
      </form>
    </section>
    <section className="panel supporting-evidence">
      <div className="panel-heading">
        <h2>Supporting evidence</h2>
        <button className="icon-button" aria-label={sourcesOpen ? 'Collapse evidence' : 'Expand evidence'}
          aria-expanded={sourcesOpen} aria-controls="investigation-sources" onClick={() => setSourcesOpen(!sourcesOpen)}>
          <FileText size={15}/>
        </button>
      </div>
      <div id="investigation-sources" hidden={!sourcesOpen}>
        {sources.length === 0 && <p className="source-empty">{active ? 'Evidence appears as the investigation completes.' :
          'Collected tool results and citations appear here.'}</p>}
        {sources.map(entry => <EvidenceEntry entry={entry} key={entry.evidence_id}/>)}
      </div>
    </section>
  </div>;
}
