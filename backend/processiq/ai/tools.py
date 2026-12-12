"""Read-only typed tools. Authorization is enforced independently of the model."""
from collections import Counter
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

class ExceptionSearch(Arguments):
    rule: Literal['invoice_evidence_missing', 'invoice_order', 'repeated_activity'] = 'invoice_evidence_missing'
    limit: int = Field(default=3, ge=1, le=5)

class Documents(Arguments):
    query: str = Field(min_length=1, max_length=1000)
    limit: int = Field(default=5, ge=1, le=8)

class Citation(Arguments):
    citation: str = Field(min_length=1, max_length=200)

TOOLS = {
    'search_cases': (SearchCases, 'Find item IDs by substring when an exact item ID is unknown.'),
    'case_timeline': (CaseID, 'Read the recorded event timeline for one exact item ID.'),
    'operational_kpis': (KPIs, 'Read exact case and event counts, percentiles and review totals, optionally for a category.'),
    'process_diagnostics': (Diagnostics, 'Rank transition gaps, process variants or items with repeated activities.'),
    'invoice_rework': (Arguments, 'Find repeated invoice correction or reversal events. Takes an empty object.'),
    'find_exceptions': (ExceptionSearch, 'Find item IDs and supporting screening findings for a selected rule.'),
    'compliance_checks': (CaseID, 'Screen one item for missing invoice evidence, ordering or repeated activities.'),
    'search_documents': (Documents, 'Retrieve fictional procurement policies with authorized stable citations.'),
    'inspect_citation': (Citation, 'Read one authorized policy passage by exact citation ID.'),
}

def tool_schemas(names=None, *, documented=False):
    result = []
    for name, (model, description) in TOOLS.items():
        if names is not None and name not in names:
            continue
        parameters = model.model_json_schema()
        if not documented:
            parameters.pop("title", None)
            for prop in parameters.get("properties", {}).values():
                prop.pop("title", None)
        result.append({'type': 'function', 'function': {'name': name, 'description': description,
                       'parameters': parameters}})
    return result


class MissingItem(LookupError):
    pass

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
            raise MissingItem('Case not found')
        if name == 'compliance_checks':
            return {'case_id': case.case_id, 'findings': compliance(case)}
        return {**case_summary(case), 'events': [{'activity': e.activity, 'timestamp': e.timestamp.isoformat()} for e in case.ordered]}
    if name == 'operational_kpis':
        return calculate([c for c in cases.values() if args.category is None or c.attributes.get('Item Category', 'Unknown') == args.category])['kpis']
    if name == 'invoice_rework':
        return invoice_rework(cases)
    if name == 'find_exceptions':
        matches = []
        for case in cases.values():
            findings = [finding for finding in compliance(case) if finding["rule"] == args.rule]
            if findings:
                matches.append({"case_id": case.case_id, "findings": findings})
                if len(matches) == args.limit:
                    break
        return matches
    if name == 'process_diagnostics':
        if args.kind == 'rework':
            return [case_summary(c) for c in cases.values() if len({e.activity for e in c.events}) < len(c.events)][:args.limit]
        return calculate(list(cases.values()))['edges' if args.kind == 'bottlenecks' else 'variants'][:args.limit]
    if name == 'search_documents':
        return search(actor, args.query, args.limit)
    return inspect_citation(actor, args.citation)


def invoice_rework(cases):
    correction_types = {
        "Cancel Invoice Receipt", "Cancel Subsequent Invoice", "Reverse Invoice", "Correct Invoice",
    }
    matches = []
    other_repetitions = []
    for case in cases.values():
        counts = Counter(event.activity for event in case.events)
        corrections = [event for event in case.ordered if event.activity in correction_types]
        if len(corrections) > 1:
            matches.append({
                "case_id": case.case_id,
                "correction_events": [{"activity": event.activity, "timestamp": event.timestamp.isoformat()}
                                      for event in corrections[:12]],
                "correction_event_count": len(corrections),
            })
        elif len(other_repetitions) < 3 and any(value > 1 for value in counts.values()):
            other_repetitions.append({"case_id": case.case_id,
                                      "repeated_activities": {key: count for key, count in counts.items() if count > 1}})
    return {"scanned_items": len(cases), "matched_items": len(matches), "examples": matches[:5],
            "other_repetition_examples": other_repetitions, "activity_types_checked": sorted(correction_types)}
