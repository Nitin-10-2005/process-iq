import { useState } from 'react';
import type { FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Citation } from './investigations';
import type { Passage } from './investigations';
import { api, call, WorkspaceAccess } from './workspace-client';
import type { Actor } from './workspace-client';

type Document = { id: string; title: string; owner_id: string; allowed_roles: string[]; current_version: number };
type Version = { version: number; filename: string; checksum: string; embedding_model: string };
type Evaluation = { id: string; kind: string; config: Record<string, string>; created_at: string; results: {
  provider?: string; dataset?: string; end_to_end?: { status: string };
  summary?: { catalog: number; executed: number; skipped: number; native_executed: number; native_passed: number;
    retrieval_executed: number; fixture_executed: number; gate_executed?: number; latency_p50_ms: number | null; latency_p95_ms: number | null;
    input_tokens: number; output_tokens: number };
  results?: Record<string, { id: string; category: string; status: string; path?: string; latency_ms?: number;
    input_tokens?: number; output_tokens?: number; error?: string | null; reason?: string;
    measurements?: Record<string, { hit_at_3: boolean; reciprocal_rank: number }>;
    checks?: { criterion: string; passed: boolean }[] }>;
  knowledge?: { queries: Array<{ question: string; expected_document: string; hybrid: { recall_at_k: number; mrr: number } }> };
  runs?: Array<{ id: string; question: string; status: string; error: string | null;
    tool_selection_passed?: boolean; citation_passed?: boolean; numerical_accuracy_passed?: boolean }>;
} };
type Account = { id: string; email: string; role: Actor['role']; active: boolean };
type Admin = { accounts: Account[]; models: { name: string; digest: string }[]; ollama: string; worker_enabled: boolean;
  dataset: { provenance: string; profile: string; sha256: string }; ingestion: Record<string, unknown>;
  events: { id: number; created_at: string; action: string; target_id: string }[] };

function errorMessage(error: unknown) {
  return error instanceof Error ? error.message : 'Request failed';
}

export function Knowledge() {
  return <WorkspaceAccess>{actor => <KnowledgeWorkspace actor={actor} />}</WorkspaceAccess>;
}

function KnowledgeWorkspace({ actor }: { actor: Actor }) {
  const [matches, setMatches] = useState<Passage[] | null>(null);
  const [selected, setSelected] = useState<Document | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [uploadStatus, setUploadStatus] = useState('');
  const documents = useQuery({ queryKey: ['documents', actor.user_id], queryFn: () => api<Document[]>('documents') });
  const versions = useQuery({
    queryKey: ['versions', actor.user_id, selected?.id], enabled: !!selected,
    queryFn: () => api<Version[]>(`documents/${selected?.id}/versions`),
  });

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const params = new URLSearchParams({ q: String(form.get('query')), mode: String(form.get('mode')) });
    setBusy(true);
    setError('');
    setMatches(null);
    try {
      setMatches(await api<Passage[]>(`knowledge/search?${params}`));
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setBusy(false);
    }
  }

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    const file = form.get('file');
    if (!(file instanceof File)) return;
    const params = new URLSearchParams({ title: String(form.get('title')), filename: file.name });
    if (selected) params.set('document', selected.id);
    if (form.get('shared')) {
      params.append('share', 'analyst');
      params.append('share', 'manager');
    }
    setError('');
    setBusy(true);
    setUploadStatus('Indexing and embedding document…');
    try {
      const outcome = await call<{ version: number; chunks: number }>(`documents?${params}`, { method: 'POST', body: file });
      setUploadStatus(`Version ${outcome.version} indexed · ${outcome.chunks} passages`);
      element.reset();
      await documents.refetch();
      if (selected) await versions.refetch();
    } catch (failure) {
      setError(errorMessage(failure));
      setUploadStatus('');
    } finally {
      setBusy(false);
    }
  }

  return <>
    {error && <p className="notice error" role="alert">{error}</p>}
    <section className="panel">
      <div className="panel-heading"><h2>Search policy passages</h2></div>
      <form onSubmit={search} className="workflow-form">
        <label>Search query<input name="query" required maxLength={1000} /></label>
        <label>Ranking<select name="mode"><option value="hybrid">Hybrid</option>
          <option value="lexical">Lexical</option><option value="semantic">Semantic</option></select></label>
        <button className="secondary" disabled={busy}>Search passages</button>
      </form>
      {matches?.length === 0 && <p>No accessible matches.</p>}
      {matches?.map(passage => <div className="evidence-entry" key={passage.citation}>
        <h3>{passage.title}</h3><p>{passage.heading} · version {passage.version}</p>
        <Citation citation={passage.citation} />
      </div>)}
    </section>
    <div className="grid investigation-grid">
      <section className="panel">
        <div className="panel-heading"><h2>Document library</h2></div>
        {documents.isError && <p role="alert">{documents.error.message}</p>}
        {documents.data?.length === 0 && <p>No indexed documents.</p>}
        <div className="run-list">{documents.data?.map(document => <button key={document.id}
          aria-pressed={selected?.id === document.id} className={selected?.id === document.id ? 'run-row selected' : 'run-row'}
          onClick={() => setSelected(selected?.id === document.id ? null : document)}>
          <span>{document.title}</span><span className="tag">v{document.current_version}</span></button>)}</div>
        {selected && <div className="evidence-entry"><h3>Version history</h3>
          {versions.isError && <p role="alert">{versions.error.message}</p>}
          {versions.data?.map(version => <p key={version.version}>v{version.version} · {version.filename} · {version.embedding_model}
            <br /><code>{version.checksum}</code></p>)}
        </div>}
      </section>
      <section className="panel">
        <div className="panel-heading"><h2>{selected ? 'Index a new version' : 'Index a document'}</h2>
          {selected && <button className="secondary" onClick={() => setSelected(null)}>New document</button>}</div>
        {uploadStatus && <p role="status">{uploadStatus}</p>}
        {selected && selected.owner_id !== actor.user_id && actor.role !== 'admin'
          ? <p>Version updates require the document owner or an administrator.</p>
          : <form className="workflow-form" onSubmit={upload} key={selected?.id ?? 'new'}>
            <label>Title<input name="title" defaultValue={selected?.title} maxLength={200} required /></label>
            <label>PDF, Markdown or text file<input type="file" name="file" accept=".pdf,.md,.txt" required /></label>
            {actor.role === 'admin' && <label className="checkbox"><input name="shared" type="checkbox"
              defaultChecked={!!selected?.allowed_roles.includes('manager')} /> Share with analysts and managers</label>}
            <button className="secondary" disabled={busy}>Index document</button>
          </form>}
      </section>
    </div>
  </>;
}

export function Evaluations() {
  return <WorkspaceAccess>{actor => <EvaluationResults actor={actor} />}</WorkspaceAccess>;
}

const checkGroups = [
  ['Tool and argument checks', /^(tool=|arg\.|correct item timeline|screening, timeline)/],
  ['Citation checks', /^(cite=|section=|cites |required retrievable)/],
  ['Exact-value checks', /^(kpi\.|edge=|exact ranking|zero matches|scanned)/],
  ['Abstention checks', /abstain|abstention/],
] as const;

function MeasuredQuality({ results }: { results: Evaluation['results']['results'] }) {
  const rows = Object.values(results ?? {});
  const checks = rows.flatMap(row => row.checks ?? []);
  const outcomes = checkGroups.flatMap(([label, pattern]) => {
    const matched = checks.filter(check => pattern.test(check.criterion));
    return matched.length ? [{ label, value: `${matched.filter(check => check.passed).length} / ${matched.length}` }] : [];
  });
  const retrieval = ['hybrid', 'lexical', 'semantic'].flatMap(mode => {
    const observations = rows.flatMap(row => row.measurements?.[mode] ? [row.measurements[mode]] : []);
    return observations.length ? [{
      mode, samples: observations.length, hits: observations.filter(row => row.hit_at_3).length,
      mrr: observations.reduce((total, row) => total + row.reciprocal_rank, 0) / observations.length,
    }] : [];
  });
  return <>
    {!!outcomes.length && <dl className="evaluation-summary" aria-label="Recorded check outcomes">
      {outcomes.map(row => <div key={row.label}><dt>{row.label}</dt><dd>{row.value}</dd></div>)}
    </dl>}
    {!!retrieval.length && <div className="table-scroll retrieval-score" tabIndex={0} role="region" aria-label="Document retrieval quality">
      <table><thead><tr><th>Ranking</th><th>Recall@3</th><th>MRR</th></tr></thead>
        <tbody>{retrieval.map(row => <tr key={row.mode}><th scope="row">{row.mode}</th>
          <td>{row.hits} / {row.samples}</td><td>{row.mrr.toFixed(2)}</td></tr>)}</tbody>
      </table>
    </div>}
  </>;
}

function EvaluationResults({ actor }: { actor: Actor }) {
  const measurements = useQuery({ queryKey: ['evaluations', actor.user_id], queryFn: () => api<Evaluation[]>('evaluations') });
  return <section className="panel">
    <div className="panel-heading"><h2>Recorded evaluation runs</h2>
      <button className="secondary" onClick={() => void measurements.refetch()}>Refresh runs</button></div>
    {measurements.isError && <p role="alert">{measurements.error.message}</p>}
    {measurements.data?.length === 0 && <p>No evaluation runs are available for this account.</p>}
    {measurements.data?.map(measurement => <article className="workflow-record" key={measurement.id}>
      <div className="workflow-toolbar"><h3>{measurement.config.provider ?? measurement.kind}</h3>
        <time dateTime={measurement.created_at}>{new Date(measurement.created_at).toLocaleString()}</time></div>
      <p>{measurement.results.dataset}</p>
      {measurement.results.summary && <dl className="evaluation-summary">
        <div><dt>Cases executed</dt><dd>{measurement.results.summary.executed} / {measurement.results.summary.catalog}</dd></div>
        <div><dt>Native graph passed</dt><dd>{measurement.results.summary.native_passed} / {measurement.results.summary.native_executed}</dd></div>
        <div><dt>Native p95</dt><dd>{measurement.results.summary.latency_p95_ms === null ? 'Pending' :
          `${(measurement.results.summary.latency_p95_ms / 1000).toFixed(1)} s`}</dd></div>
        <div><dt>Output tokens</dt><dd>{measurement.results.summary.output_tokens.toLocaleString()}</dd></div>
        <div><dt>Hybrid retrieval cases</dt><dd>{measurement.results.summary.retrieval_executed}</dd></div>
        <div><dt>Deterministic cases</dt><dd>{measurement.results.summary.fixture_executed + (measurement.results.summary.gate_executed ?? 0)}</dd></div>
      </dl>}
      {measurement.results.end_to_end && <p>Human-approved workflow · {measurement.results.end_to_end.status}</p>}
      <MeasuredQuality results={measurement.results.results}/>
      <details><summary>Retrieval and investigation results</summary>
        {measurement.results.results && <div className="table-scroll" tabIndex={0} role="region" aria-label="Benchmark cases">
          <table><thead><tr><th>Case</th><th>Category</th><th>Execution</th><th>Result</th><th>Latency</th></tr></thead>
            <tbody>{Object.values(measurement.results.results).map(row => <tr key={row.id}>
              <td>{row.id}</td><td>{row.category}</td><td>{row.path?.replaceAll('-', ' ') ?? '—'}</td>
              <td><span className="tag">{row.status}</span>{(row.error ?? row.reason) && <span className="benchmark-error"> {row.error ?? row.reason}</span>}
                {!!row.checks?.some(check => !check.passed) && <details><summary>Failed checks</summary>
                  <ul>{row.checks.filter(check => !check.passed).map(check => <li key={check.criterion}>{check.criterion}</li>)}</ul>
                </details>}</td>
              <td>{row.latency_ms === undefined ? '—' : `${(row.latency_ms / 1000).toFixed(1)} s`}</td>
            </tr>)}</tbody></table>
        </div>}
        {measurement.results.knowledge?.queries.map(row => <p key={row.question}>
          {row.question} · hybrid recall@3 {row.hybrid.recall_at_k} · MRR {row.hybrid.mrr}</p>)}
        {measurement.results.runs?.map(run => <div className="evidence-entry" key={run.id}>
          <strong>{run.question}</strong><p>{run.status} {run.error}</p>
          {run.tool_selection_passed !== undefined && <p>Tool selection · {run.tool_selection_passed ? 'passed' : 'failed'}</p>}
          {run.citation_passed !== undefined && <p>Citation · {run.citation_passed ? 'passed' : 'failed'}</p>}
          {run.numerical_accuracy_passed !== undefined && <p>Numerical accuracy · {run.numerical_accuracy_passed ? 'passed' : 'failed'}</p>}
        </div>)}
      </details>
    </article>)}
  </section>;
}

export function Administration() {
  return <WorkspaceAccess>{actor => actor.role === 'admin' ? <AdminWorkspace actor={actor} /> :
    <section className="panel"><h2>Access denied</h2><p>Administrator access required.</p></section>}</WorkspaceAccess>;
}

function AdminWorkspace({ actor }: { actor: Actor }) {
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const workspace = useQuery({ queryKey: ['administration', actor.user_id], queryFn: () => api<Admin>('administration') });
  async function update(event: FormEvent<HTMLFormElement>, account: Account) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setError('');
    setBusy(true);
    try {
      await api(`administration/users/${account.id}`, 'POST', { role: form.get('role'), active: form.get('active') === 'on' });
      await workspace.refetch();
    } catch (failure) {
      setError(errorMessage(failure));
    } finally {
      setBusy(false);
    }
  }
  if (workspace.isPending) return <p className="notice" role="status">Checking workspace…</p>;
  if (workspace.isError) return <p className="notice error" role="alert">{workspace.error.message}</p>;
  const state = workspace.data;
  return <>
    {error && <p role="alert" className="notice error">{error}</p>}
    <section className="panel"><div className="panel-heading"><h2>Runtime readiness</h2>
      <button className="secondary" onClick={() => void workspace.refetch()}>Refresh readiness</button></div>
      <p>Native Ollama {state.ollama} · investigation worker {state.worker_enabled ? 'enabled' : 'disabled'}</p>
      {state.models.map(model => <p key={model.name}><strong>{model.name}</strong> <code>{model.digest}</code></p>)}
      <p>{state.dataset.provenance} · {state.dataset.profile} · <code>{state.dataset.sha256}</code></p>
      <details><summary>Ingestion quality</summary><pre>{JSON.stringify(state.ingestion, null, 2)}</pre></details>
    </section>
    <section className="panel"><div className="panel-heading"><h2>Workspace access</h2></div>
      {state.accounts.map(account => <form className="access-row" key={`${account.id}:${account.role}:${account.active}`}
        onSubmit={event => void update(event, account)}>
        <span>{account.email}</span>
        {account.id === actor.user_id ? <span className="tag">Current administrator</span> : <>
          <select name="role" aria-label={`Role for ${account.email}`} defaultValue={account.role}>
            <option value="analyst">Analyst</option><option value="manager">Manager</option><option value="admin">Administrator</option>
          </select>
          <label><input name="active" type="checkbox" defaultChecked={account.active} /> Active</label>
          <button className="secondary" disabled={busy}>Save access</button>
        </>}
      </form>)}
    </section>
    <section className="panel"><div className="panel-heading"><h2>Recent audit events</h2></div>
      {state.events.length === 0 && <p>No audit events recorded.</p>}
      <ol className="audit-list">{state.events.map(event => <li key={event.id}>
        <strong>{event.action}</strong><span>{event.target_id}</span>
        <time dateTime={event.created_at}>{new Date(event.created_at).toLocaleString()}</time>
      </li>)}</ol>
    </section>
  </>;
}
