import React, { useEffect, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { BarChart3, GitBranch, Search, ShieldCheck, Moon, Sun, ArrowUpRight, RefreshCw, X, Layers3, ListChecks, BookOpen, Sparkles, Activity, FlaskConical, Settings } from 'lucide-react';
import * as echarts from 'echarts/core';
import { BarChart, GraphChart, LineChart } from 'echarts/charts';
import { GridComponent, TooltipComponent } from 'echarts/components';
import { CanvasRenderer } from 'echarts/renderers';
import type { EChartsOption } from 'echarts';
import { Workflows } from './workflows';
import type { LinkedDraft } from './workflows';
import { Investigations } from './investigations';
import { Administration, Evaluations, Knowledge } from './intelligence';
import { WorkspaceGate } from './workspace-client';
import './style.css';

echarts.use([BarChart, GraphChart, LineChart, GridComponent, TooltipComponent, CanvasRenderer]);

type CaseRow = {case_id:string; event_count:number; observed_hours:number; category:string; company:string; first_activity:string; last_activity:string; finding_count:number};
type Finding = {case_id:string; rule:string; severity:string; detail:string};
type Sort = 'source' | 'case_id' | 'event_count' | 'observed_hours' | 'finding_count';
type Analytics = {start_dates:{date:string;items:number}[];kpis:{cases:number; events:number; variants:number; median_observed_hours:number; p90_observed_hours:number; rework_cases:number; review_findings:number}; metadata:{provenance:string; source:string; quality:{traces_seen:number; selected_cases:number; errors:Record<string,number>; warnings:Record<string,number>}}; nodes:{activity:string;count:number}[]; edges:{source:string;target:string;count:number;mean_hours:number;p90_hours:number}[]; variants:{activities:string[];count:number}[]; categories:{name:string;cases:number;median_hours:number}[]; organizations:{name:string;cases:number;median_hours:number}[]; findings:Finding[]; duration_distribution:{case_id:string;hours:number}[]; interpretation:string};
type Timeline = CaseRow & {attributes:Record<string,string>; events:{activity:string;timestamp:string;resource:string;source_index:number}[]; findings:Finding[]};
async function get<T,>(path:string, signal?:AbortSignal):Promise<T> { const response=await fetch(`/api/v1/${path}`,{signal}); if(!response.ok)throw new Error(`Request failed (${response.status})`); return response.json(); }
function Chart({ option, label, onActivity, onItem }: { option: EChartsOption; label: string; onActivity?: (activity: string) => void; onItem?: (item: string) => void }) {
 const ref=useRef<HTMLDivElement>(null);
 useEffect(()=>{
   if(!ref.current)return;
   const chart=echarts.init(ref.current);
   chart.setOption(option);
   chart.on('click', event => { if (event.dataType === 'node') onActivity?.(event.name);
     if (event.seriesType === 'bar') onItem?.(event.name); });
   const observer=new ResizeObserver(()=>chart.resize());
   observer.observe(ref.current);
   return()=>{observer.disconnect();chart.dispose();};
 },[option,onActivity,onItem]);
 return <div className="chart" role="img" aria-label={label} ref={ref}/>;
}
const sections=[{name:'Command Center',icon:BarChart3},{name:'Process Intelligence',icon:GitBranch},{name:'Transactions',icon:Search},{name:'Compliance & Risk',icon:ShieldCheck},{name:'Workflow Automation',icon:ListChecks},{name:'Knowledge Intelligence',icon:BookOpen},
 {name:'AI Investigation',icon:Sparkles},{name:'Agent Operations',icon:Activity},{name:'Evaluation & LLMOps',icon:FlaskConical},{name:'Administration',icon:Settings}];
const viewPaths = ['command', 'process', 'transactions', 'risk', 'workflow', 'knowledge', 'investigate', 'operations', 'evaluation', 'admin'];
function App(){
 const [view,setView]=useState(()=>Math.max(0,viewPaths.indexOf(new URLSearchParams(location.search).get('view') ?? ''))),[query,setQuery]=useState(''),[category,setCategory]=useState(''),[offset,setOffset]=useState(0),[selected,setSelected]=useState<string|null>(null);
 useEffect(()=>{
   const url=new URL(location.href);
   if(view===0)url.searchParams.delete('view');else url.searchParams.set('view',viewPaths[view]);
   history.replaceState(null,'',url);
 },[view]);
 const trigger=useRef<HTMLElement|null>(null);
 useEffect(()=>{
   if(!selected)return;
   const dialog = document.querySelector<HTMLElement>('[role="dialog"]');
   function trap(event:KeyboardEvent){
     if(event.key!=='Tab'||!dialog)return;
     const elements=Array.from(dialog.querySelectorAll<HTMLElement>('button:not([disabled]), [href], input:not([disabled])'));
     const first=elements.at(0),last=elements.at(-1);
     if(event.shiftKey&&document.activeElement===first){event.preventDefault();last?.focus();}
     else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first?.focus();}
   }
   document.addEventListener('keydown',trap);
   return()=>{document.removeEventListener('keydown',trap);trigger.current?.focus();};
 },[selected]);
 const [processCategory,setProcessCategory]=useState(''),[processCompany,setProcessCompany]=useState('');
 const [start,setStart]=useState(''),[end,setEnd]=useState(''),[activity,setActivity]=useState('');
 const [linked,setLinked]=useState<LinkedDraft>(),[starter,setStarter]=useState<string>();
 const [dark,setDark]=useState(()=>localStorage.getItem('processiq-theme')==='dark');
 useEffect(()=>{document.documentElement.dataset.theme=dark?'dark':'light';localStorage.setItem('processiq-theme',dark?'dark':'light');},[dark]);
 const [caseActivity,setCaseActivity]=useState('');
 const [sort,setSort]=useState<{key:Sort;descending:boolean}>({key:'source',descending:false});
 const approvals=useQuery({
   queryKey:['workflow-summary'],enabled:view===0,retry:false,
   queryFn:async({signal})=>{
     const response=await fetch('/api/v1/workflows/summary',{signal});
     if(response.status===401)return null;
     if(!response.ok)throw new Error('Approval queue unavailable');
     return response.json() as Promise<{pending:number}>;
   },
 });
 const data=useQuery({queryKey:['analytics'],queryFn:({signal})=>get<Analytics>('analytics',signal)});
 const cases=useQuery({queryKey:['cases',query,category,offset,sort,caseActivity],queryFn:({signal})=>get<{total:number;items:CaseRow[]}>(`cases?q=${encodeURIComponent(query)}&category=${encodeURIComponent(category)}&offset=${offset}&limit=12&${caseActivity ? `activity=${encodeURIComponent(caseActivity)}&` : ''}sort=${sort.key}&descending=${sort.descending}`.replace('&category=&','&'),signal),enabled:view===2});
 const timeline=useQuery({queryKey:['case',selected],queryFn:({signal})=>get<Timeline>(`cases/${encodeURIComponent(selected!)}`,signal),enabled:!!selected});
 const processFilters = new URLSearchParams();
 if (processCategory) processFilters.set('category',processCategory);
 if (processCompany) processFilters.set('company',processCompany);
 if (start) processFilters.set('start',start);
 if (end) processFilters.set('end',end);
 const filtered = useQuery({queryKey:['analytics','process',processFilters.toString()],
   queryFn:({signal})=>get<Analytics>(`analytics?${processFilters}`,signal),
   enabled:view===1 && processFilters.size>0});
 const base=data.data;
 const a=view===1 && processFilters.size>0 && filtered.data ? filtered.data : base;
 const [minTransitions,setMinTransitions]=useState(1);
 const visibleEdges=a?.edges.filter(edge=>edge.count>=minTransitions&&(!activity||edge.source===activity||edge.target===activity))??[];
 const activityNode=a?.nodes.find(node=>node.activity===activity);
 const graphEdges=[...visibleEdges].sort((left,right)=>right.count-left.count).slice(0,40);
 function sortCases(key:Sort){setOffset(0);setSort(previous=>({key,descending:previous.key===key?!previous.descending:key!=='case_id'}));}
 function sortHeader(key:Sort, label:string){return <th aria-sort={sort.key===key?(sort.descending?'descending':'ascending'):'none'}>
  <button className="table-sort" onClick={()=>sortCases(key)}>{label}{sort.key===key && <span aria-hidden="true">{sort.descending?' ↓':' ↑'}</span>}</button>
 </th>;}
 const visibleActivities=new Set(graphEdges.flatMap(edge=>[edge.source,edge.target]));
 if(activity)visibleActivities.add(activity);

 function openCase(id:string){trigger.current=document.activeElement as HTMLElement;setSelected(id);}
 function navigate(index:number){setView(index);if(index===4)setLinked(undefined);if(index===6)setStarter(undefined);}
 function draftWorkflow(draft:LinkedDraft){setLinked(draft);setView(4);}
 function investigateCase(id:string){setStarter(`Get the timeline for ${id} and retrieve the relevant fictional invoice intake policy.`);setSelected(null);setView(6);}

 function workspace(account?:ReactNode, sessionError?:string) { return <div className="app"><aside className="sidebar"><a className="brand" href="/" onClick={e=>{e.preventDefault();setView(0);}}><span className="brand-mark"><Layers3 size={20}/></span>ProcessIQ<span className="ai">AI</span></a><div className="workspace">Procurement operations</div><nav aria-label="Main navigation">{sections.map((s,i)=><button key={s.name} className={view===i?'nav active':'nav'} aria-current={view===i?'page':undefined} onClick={()=>navigate(i)}><s.icon size={18}/>{s.name}</button>)}</nav><div className="sidebar-bottom"><div className="avatar">PI</div><span>Local workspace</span></div></aside>
 <div className="body"><header><div className="breadcrumb">Workspace <span>/</span> {sections[view].name}</div><div className="header-actions">{account ?? <span className="local-label">Local workspace</span>}<button className="icon-button" aria-label={dark?'Use light theme':'Use dark theme'} onClick={()=>setDark(!dark)}>{dark?<Sun size={18}/>:<Moon size={18}/>}</button></div></header><main className={view>=4 ? "workspace-private" : undefined}><div className="page-heading"><div><h1>{sections[view].name}</h1></div>{view<4&&<button className="secondary" disabled={data.isFetching} onClick={()=>{void data.refetch();if(view===1&&processFilters.size)void filtered.refetch();if(view===2)void cases.refetch();}}><RefreshCw size={15}/> Refresh data</button>}</div>
 {sessionError&&<p role="alert" className="notice error">{sessionError}</p>}
 {view===4?<Workflows linked={linked}/>:view===5?<Knowledge/>:view===6?<Investigations starter={starter} onDraft={draftWorkflow}/>:view===7?<Investigations key='operations' operations onDraft={draftWorkflow}/>:view===8?<Evaluations/>:view===9?<Administration/>:data.isPending?<div role="status" className="notice">Loading process analytics…</div>:data.isError?<div role="alert" className="notice error">{data.error.message}. Start the API and retry using Refresh data.</div>:a&&<><div className="provenance"><span className="badge">{a.metadata.provenance==='synthetic'?'SYNTHETIC FIXTURE':'BPI 2019 SAMPLE'}</span><span>{a.metadata.quality.selected_cases} purchase-order items · {a.metadata.source} · deterministic analytics</span></div>
 {view===0&&<><div className="metrics">{[['Observed items',a.kpis.cases,'Whole purchase-order item traces'],['Median observed span',`${a.kpis.median_observed_hours}h`,'First to last recorded event'],['P90 observed span',`${a.kpis.p90_observed_hours}h`,'Interpolated 90th percentile'],['Items with repetition',a.kpis.rework_cases,'At least one repeated activity']].map(([label,value,note])=><section className="metric" key={label}><span>{label}</span><strong>{value}</strong><small>{note}</small></section>)}</div><div className="grid two"><section className="panel"><div className="panel-heading"><div><h2>Observed item spans</h2><p>Distribution across selected cases · hours</p></div><span className="tag">{a.kpis.events} events</span></div><Chart label="Observed duration per purchase-order item" onItem={openCase} option={{color:['#168083'],tooltip:{trigger:'axis'},grid:{left:45,right:20,top:20,bottom:45},xAxis:{type:'category',data:a.duration_distribution.map(d=>d.case_id),axisLabel:{show:false}},yAxis:{type:'value',name:'Hours',splitLine:{lineStyle:{color:'#d8dce444'}}},series:[{type:'bar',data:a.duration_distribution.map(d=>d.hours),barMaxWidth:18,itemStyle:{borderRadius:[3,3,0,0]}}]}}/></section><section className="panel"><div className="panel-heading"><div><h2>Category comparison</h2><p>Observed medians · association only</p></div></div><div className="comparison">{a.categories.map(c=><div key={c.name}><div><strong>{c.name}</strong><span>{c.median_hours}h</span></div><progress value={c.median_hours} max={Math.max(1,...a.categories.map(x=>x.median_hours))}/><small>{c.cases} selected items</small></div>)}</div></section></div><div className="grid two overview-details"><section className="panel"><div className="panel-heading"><div><h2>Item starts over time</h2>
 <p>First recorded event per item · daily UTC counts</p></div></div>
 <Chart label="Purchase-order item starts by UTC date" option={{color:['#168083'],tooltip:{trigger:'axis'},
 grid:{left:42,right:22,top:25,bottom:38},xAxis:{type:'time'},yAxis:{type:'value',minInterval:1},
 series:[{type:'line',showSymbol:true,data:a.start_dates.map(row=>[row.date,row.items])}]}}/>
 </section><section className="panel attention-panel"><div className="panel-heading"><h2>Review queue</h2></div>
 <div className="attention-row"><div><strong>{a.kpis.review_findings}</strong><p>Screening findings</p></div>
 <button className="text-button" onClick={()=>navigate(3)}>Review exceptions <ArrowUpRight size={15}/></button></div>
 <div className="attention-row"><div><strong>{approvals.data?.pending ?? '—'}</strong><p>{approvals.data ? 'Visible proposals pending approval' : approvals.isError ? 'Approval count unavailable' : approvals.isPending ? 'Checking approval queue' : 'Sign in to see pending approvals'}</p></div>
 <button className="text-button" onClick={()=>navigate(4)}>Open workflows <ArrowUpRight size={15}/></button></div>
 </section></div><section className="panel"><div className="panel-heading"><div><h2>Transitions to inspect</h2><p>Highest mean elapsed time between consecutive events</p></div><button className="text-button" onClick={()=>setView(1)}>Explore process <ArrowUpRight size={16}/></button></div><EdgeTable rows={a.edges.slice(0,4)}/></section></>}
 {view===1&&<><section className="panel">
  <div className="panel-heading"><h2>Process filters</h2></div>
  <div className="process-filters">
    <label>Category<select value={processCategory} onChange={event=>{setProcessCategory(event.target.value);setActivity('');}}><option value="">All categories</option>{base?.categories.map(row=><option key={row.name}>{row.name}</option>)}</select></label>
    <label>Company<select value={processCompany} onChange={event=>{setProcessCompany(event.target.value);setActivity('');}}><option value="">All companies</option>{base?.organizations.map(row=><option key={row.name}>{row.name}</option>)}</select></label>
    <label>First event from<input type="date" value={start} onChange={event=>{setStart(event.target.value);setActivity('');}}/></label>
    <label>First event through<input type="date" value={end} onChange={event=>{setEnd(event.target.value);setActivity('');}}/></label>
    <button className="secondary" onClick={()=>{setProcessCategory('');setProcessCompany('');setStart('');setEnd('');setActivity('');}}>Clear filters</button>
  </div>
  {processFilters.size>0&&filtered.isFetching&&<p role="status">Updating observed traces…</p>}
  {processFilters.size>0&&filtered.isError&&<p role="alert" className="notice error">{filtered.error.message}</p>}
 </section><section className="panel"><div className="panel-heading"><div><h2>Directly-follows network</h2><p>Observed consecutive activities · drag to pan or scroll to zoom</p></div><span className="tag">{a.kpis.variants} variants</span></div><div className="map-controls"><label className="activity-select">Focus activity<select value={activity} onChange={event=>setActivity(event.target.value)}><option value="">All activities</option>{a.nodes.map(node=><option key={node.activity}>{node.activity}</option>)}</select></label>
  <label className="activity-select">Minimum transitions
   <select value={minTransitions} onChange={event=>setMinTransitions(Number(event.target.value))}>
    <option value={1}>All transitions</option>
    {[5,10,25,50,100].filter(limit=>a.edges.some(edge=>edge.count>=limit)||limit===minTransitions).map(limit=>
     <option key={limit} value={limit}>{limit} or more</option>)}
   </select>
  </label>
 </div>
 <div className="map-summary"><strong>{activity || 'All activities'}</strong>
 <span>{graphEdges.length} of {visibleEdges.length} matching transitions on the map</span>
 {activity && <button className="text-button" onClick={()=>setActivity('')}>Clear focus</button>}</div>
 <div className={activityNode ? "process-map process-map-focused" : "process-map"}>
 {visibleEdges.length===0?<p className="notice map-empty">No transitions match these filters.</p>:<Chart label="Interactive directly follows process graph"  onActivity={setActivity} option={{tooltip:{renderMode:'richText'},series:[{type:'graph',layout:'force',roam:true,draggable:true,emphasis:{focus:'adjacency'},force:{repulsion:550,edgeLength:150},top:40,bottom:45,left:55,right:55,symbolSize:34,label:{show:true,position:'bottom',fontSize:10,color:dark?'#e7e9f4':'#242735',textBorderWidth:0,formatter:'{b}'},edgeSymbol:['none','arrow'],edgeSymbolSize:9,edgeLabel:{show:!!activity || graphEdges.length<=12,formatter:'{c}',color:dark?'#dcecf0':'#223a42',fontSize:10},lineStyle:{color:dark?'#53918e':'#648c8e',width:2,curveness:.12},itemStyle:{color:'#168083'},data:a.nodes.filter(node=>visibleActivities.has(node.activity)).map(n=>({name:n.activity,value:n.count,symbolSize:Math.min(58,22+Math.sqrt(n.count)),itemStyle:{color:n.activity===activity?'#d89640':'#168083'}})),links:graphEdges.map(e=>({source:e.source,target:e.target,value:e.count,lineStyle:{width:Math.min(7,1+Math.log10(e.count)*2)}}))}]}}/>}{activityNode&&<aside className="process-inspector" aria-label="Selected activity">
 <h3>{activityNode.activity}</h3><p>{activityNode.count} recorded events</p>
 <button className="text-button" onClick={()=>{setQuery('');setCategory('');setCaseActivity(activity);setOffset(0);setView(2);}}>
  Open related transactions <ArrowUpRight size={15}/>
 </button>
 <ol>{visibleEdges.slice(0,4).map(edge=><li key={`${edge.source}|${edge.target}`}>
  <strong>{edge.source} → {edge.target}</strong><span>{edge.count} transitions · {edge.mean_hours}h mean</span>
 </li>)}</ol>
 </aside>}</div></section><section className="panel"><div className="panel-heading"><div><h2>Transition performance</h2><p>Waiting, processing and unrecorded time may all contribute</p></div></div><EdgeTable rows={visibleEdges}/></section><section className="panel"><div className="panel-heading"><h2>Process variants</h2></div>{a.variants.map(v=><div className="variant" key={v.activities.join('|')}><p>{v.activities.join(' → ')}</p><strong>{v.count} items</strong></div>)}</section></>}
 {view===2&&<section className="panel"><div className="panel-heading"><div><h2>Purchase-order items</h2><p>Search cases and open the complete event timeline</p></div></div><div className="filters"><label className="search-input"><Search size={16}/><input aria-label="Search case ID" placeholder="Search case ID…" value={query} onChange={e=>{setQuery(e.target.value);setOffset(0);}}/></label><select aria-label="Filter category" value={category} onChange={e=>{setCategory(e.target.value);setOffset(0);}}><option value="">All categories</option>{a.categories.map(c=><option key={c.name}>{c.name}</option>)}</select>
 {caseActivity&&<button className="secondary" onClick={()=>{setCaseActivity('');setOffset(0);}} aria-label="Clear activity filter">
   {caseActivity} <X size={14}/>
 </button>}</div>{cases.isPending?<p className="notice">Loading cases…</p>:cases.isError?<p role="alert" className="notice error">{cases.error.message}. Use Refresh data to retry.</p>:<><div className="table-scroll" tabIndex={0} role="region" aria-label="Purchase-order items"><table><thead><tr>{sortHeader('case_id','Item ID')}<th>Category</th><th>Company</th>{sortHeader('event_count','Events')}{sortHeader('observed_hours','Observed span')}{sortHeader('finding_count','Review findings')}</tr></thead><tbody>{cases.data?.items.map(c=><tr key={c.case_id}><td><button className="case-link" onClick={()=>openCase(c.case_id)}>{c.case_id}</button></td><td>{c.category}</td><td>{c.company}</td><td>{c.event_count}</td><td>{c.observed_hours}h</td><td><span className={c.finding_count?'tag amber':'tag'}>{c.finding_count}</span></td></tr>)}</tbody></table></div>{cases.data?.total===0&&<p className="notice">No items match these filters.</p>}<div className="pagination"><span>{cases.data?.total} matching items</span><button disabled={offset===0} onClick={()=>setOffset(Math.max(0,offset-12))}>Previous</button><button disabled={offset+12>=(cases.data?.total??0)} onClick={()=>setOffset(offset+12)}>Next</button></div></>}</section>}
 {view===3&&<><div className="notice">These findings request human review. Procurement flow applicability and policy evidence are required before concluding noncompliance.</div><section className="panel"><div className="panel-heading"><div><h2>Evidence review queue</h2><p>{a.findings.length} deterministic screening findings</p></div></div>{a.findings.length===0?<p className="notice">No screening findings in the selected sample.</p>:a.findings.map((f,i)=><div className="finding" key={`${f.case_id}-${i}`}><span className="risk-marker"/><div><button className="case-link" onClick={()=>openCase(f.case_id)}>{f.case_id}</button><h3>{f.rule.replaceAll('_',' ')}</h3><p>{f.detail}</p></div><span className="tag amber">Needs review</span></div>)}</section><section className="panel"><div className="panel-heading"><h2>Ingestion quality</h2></div><div className="quality"><p>Traces scanned <strong>{a.metadata.quality.traces_seen}</strong></p><p>Invalid traces <strong>{Object.values(a.metadata.quality.errors).reduce((n,v)=>n+v,0)}</strong></p><p>Warnings <strong>{Object.values(a.metadata.quality.warnings).reduce((n,v)=>n+v,0)}</strong></p></div></section></>}
 <footer>{a.interpretation}</footer></>}
 </main></div>{selected&&<div className="modal-backdrop" onClick={()=>setSelected(null)}><section role="dialog" aria-modal="true" aria-label={`Timeline ${selected}`} className="drawer" onClick={e=>e.stopPropagation()} onKeyDown={e=>{if(e.key==='Escape')setSelected(null);}}><div className="panel-heading"><div><div className="eyebrow">ITEM EVIDENCE</div><h2>{selected}</h2></div><button autoFocus className="icon-button" aria-label="Close timeline" onClick={()=>setSelected(null)}><X size={20}/></button></div>{timeline.isPending?<p role="status">Loading timeline…</p>:timeline.isError?<div role="alert"><p>{timeline.error.message}</p><button onClick={()=>void timeline.refetch()}>Retry timeline</button></div>:timeline.data&&<><div className="timeline-meta">{timeline.data.category} · {timeline.data.observed_hours}h observed span</div><ol className="timeline">{timeline.data.events.map((e,i)=><li key={i}><span className="timeline-dot"/><time>{new Date(e.timestamp).toLocaleString()}</time><h3>{e.activity}</h3><p>{e.resource} · source position {e.source_index}</p></li>)}</ol><button className="secondary" onClick={()=>investigateCase(selected)}>Investigate item</button><h3>Screening evidence</h3>{timeline.data.findings.length?timeline.data.findings.map((f,i)=><p className="notice" key={i}>{f.detail}</p>):<p>No screening findings.</p>}</>}</section></div>}</div>; }
 return view<4 ? workspace() : <WorkspaceGate title={view===4 ? "Sign in to review workflows" : undefined} onBack={()=>setView(0)}>{workspace}</WorkspaceGate>;
}
function EdgeTable({rows}:{rows:Analytics['edges']}){return <div className="table-scroll" tabIndex={0} role="region" aria-label="Process transition table"><table><thead><tr><th>From activity</th><th>To activity</th><th>Transitions</th><th>Mean gap</th><th>P90 gap</th></tr></thead><tbody>{rows.map(e=><tr key={`${e.source}-${e.target}`}><td>{e.source}</td><td>{e.target}</td><td>{e.count}</td><td>{e.mean_hours}h</td><td>{e.p90_hours}h</td></tr>)}</tbody></table></div>;}
const queryClient=new QueryClient({defaultOptions:{queries:{retry:1,staleTime:30000,refetchOnWindowFocus:false}}});
createRoot(document.getElementById('root')!).render(<React.StrictMode><QueryClientProvider client={queryClient}><App/></QueryClientProvider></React.StrictMode>);
