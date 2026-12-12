"""Read-only typed tools. Authorization is enforced independently of the model."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from processiq.analytics import calculate, case_summary, compliance
from processiq.security import require_role
from processiq.services.knowledge import inspect_citation, search


class Arguments(BaseModel):
    model_config = ConfigDict(extra='forbid')

class SearchCases(Arguments):
    query: str = Field(default='', max_length=120)
    limit: int = Field(default=10, ge=1, le=20)

class CaseID(Arguments):
    case_id: str = Field(min_length=1, max_length=150)

class KPIs(Arguments):
    category: str | None = Field(default=None, max_length=150)

class Diagnostics(Arguments):
    kind: Literal['bottlenecks', 'variants', 'rework']
    limit: int = Field(default=5, ge=1, le=10)

class Documents(Arguments):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=8)

class Citation(Arguments):
    citation: str = Field(min_length=1, max_length=200)

TOOLS = {
    'search_cases': (SearchCases, 'Find procurement item IDs by substring.'),
    'case_timeline': (CaseID, 'Read complete recorded event history for an item.'),
    'operational_kpis': (KPIs, 'Calculate deterministic counts, observed duration percentiles and repetition counts.'),
    'process_diagnostics': (Diagnostics, 'Read observed transition gaps, variants or repeated activities. Association is not causation.'),
    'compliance_checks': (CaseID, 'Screen a case for evidence/order/repetition findings, requiring human review.'),
    'search_documents': (Documents, 'Retrieve fictional procurement policies with authorized stable citations.'),
    'inspect_citation': (Citation, 'Read a cited source passage with independently enforced access control.'),
}

def tool_schemas(names=None):
    return [{'type': 'function', 'function': {'name': name, 'description': description,
            'parameters': model.model_json_schema()}} for name, (model, description) in TOOLS.items()
            if names is None or name in names]

def execute_tool(name, arguments, actor, cases):
    require_role(actor, {'analyst', 'manager', 'admin'})
    if name not in TOOLS:
        raise PermissionError('Tool is not allowlisted')
    args = TOOLS[name][0].model_validate(arguments)
    if name == 'search_cases':
        return [case_summary(case) for case in cases.values() if args.query.casefold() in case.case_id.casefold()][:args.limit]
    if name in {'case_timeline', 'compliance_checks'}:
        case = cases.get(args.case_id)
        if not case:
            raise ValueError('Case not found')
        if name == 'compliance_checks':
            return {'case_id': case.case_id, 'findings': compliance(case)}
        return {**case_summary(case), 'events': [{'activity': e.activity, 'timestamp': e.timestamp.isoformat()} for e in case.ordered]}
    if name == 'operational_kpis':
        return calculate([c for c in cases.values() if args.category is None or c.attributes.get('Item Category', 'Unknown') == args.category])['kpis']
    if name == 'process_diagnostics':
        if args.kind == 'rework':
            return [case_summary(c) for c in cases.values() if len({e.activity for e in c.events}) < len(c.events)][:args.limit]
        return calculate(list(cases.values()))['edges' if args.kind == 'bottlenecks' else 'variants'][:args.limit]
    if name == 'search_documents':
        return search(actor, args.query, args.limit)
    return inspect_citation(actor, args.citation)
