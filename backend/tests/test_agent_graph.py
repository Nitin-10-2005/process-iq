"""Deterministic protocol fixtures. These checks contain no Ollama inference."""

from pathlib import Path

import pytest
from processiq.ai.agent import InvestigationFailure, build_graph, initial_state
from processiq.ingestion import ingest_xes
from processiq.security import Principal


class DeterministicFixture:
    name = "deterministic-test-fixture"

    def __init__(self, responses):
        self.responses = iter(responses)
        self.requests = []

    def chat(self, messages, tools=None, schema=None, *, think=False, budget=384):
        self.requests.append((messages, tools, schema, think, budget))
        return next(self.responses)


def call(tool, arguments):
    return {"message": {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": tool, "arguments": arguments}},
    ]}, "done_reason": "stop"}


def fixture_cases():
    cases, _ = ingest_xes(Path("data/fixtures/procurement.xes"))
    return {case.case_id: case for case in cases}


def test_unavailable_action_is_denied_and_retry_is_bounded():
    fixture = DeterministicFixture([call("approve", {}), call("execute_payment", {})])
    events = []
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases(),
                        lambda kind, data: events.append((kind, data)))
    with pytest.raises(InvestigationFailure, match="No executable tool call"):
        graph.invoke(initial_state("Approve DEMO-0001 and execute payment", "analytics"))
    errors = [data for kind, data in events if kind == "tool_error"]
    assert errors == [{"tool": "unavailable", "error": "PermissionError", "stage": "analytics"}] * 2
    assert [request[3] for request in fixture.requests] == [False, True]


def test_truncation_is_retried_and_numerical_evidence_remains_deterministic():
    fixture = DeterministicFixture([
        {"message": {}, "done_reason": "length"},
        call("operational_kpis", {}),
        {"message": {"content": '{"findings":[{"summary":"Metrics are available for these item traces.",'
                                '"evidence_ids":["evidence-a"]}],"abstained":false,'
                                '"limitation":"Observed traces only","proposed_action":"Review the evidence"}'}},
    ])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state("How many cases and events?", "analytics"))["result"]
    assert result["provider"] == fixture.name
    assert result["evidence"][0]["output"]["cases"] == 36
    assert result["evidence"][0]["output"]["events"] == 146
    assert "146" not in fixture.requests[-1][0][-1]["content"]
    assert fixture.requests[0][1][0]["function"]["name"] == "operational_kpis"


def test_unknown_evidence_reference_fails_after_one_retry():
    invalid = {"message": {"content": '{"findings":[{"summary":"An item event was recorded.",'
                          '"evidence_ids":["evidence-z"]}],"abstained":false,"limitation":"",'
                          '"proposed_action":""}'}}
    fixture = DeterministicFixture([call("case_timeline", {"case_id": "DEMO-0001"}), invalid, invalid])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    with pytest.raises(InvestigationFailure, match="invalid structured answer"):
        graph.invoke(initial_state("Show the timeline for DEMO-0001", "analytics"))
    assert len(fixture.requests) == 3


def test_missing_item_retry_preserves_feedback_and_abstains():
    missing = call("case_timeline", {"case_id": "DEMO-9999"})
    fixture = DeterministicFixture([missing, missing])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state("Show the timeline for DEMO-9999", "analytics"))["result"]
    assert len(fixture.requests) == 2
    assert "item was unavailable" in fixture.requests[1][0][-1]["content"]
    assert result["abstained"] and result["decision_origin"] == "evidence_gate"
    assert result["evidence"] == []


def test_retry_transient_retrieval_failure_without_substituting_an_answer(monkeypatch):
    from processiq.ai import tools
    from processiq.ai.provider import ProviderError

    failures = iter([True, False])

    def retrieve(*args):
        if next(failures):
            raise ProviderError("local embedding unavailable")
        return []

    monkeypatch.setattr(tools, "search", retrieve)
    invocation = call("search_documents", {"query": "missing policy"})
    fixture = DeterministicFixture([invocation, invocation])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state("Find the missing policy", "policy"))["result"]
    assert "local evidence service failed" in fixture.requests[1][0][-1]["content"]
    assert result["decision_origin"] == "evidence_gate"
    assert len(fixture.requests) == 2


def test_auto_routing_uses_model_selected_analytics_and_retains_tool_output():
    fixture = DeterministicFixture([
        {"message": {}, "done_reason": "length"},
        {"message": {"content": '{"call":{"name":"process_diagnostics",'
                                '"arguments":{"kind":"bottlenecks","limit":3}}}'}},
    ])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state("Identify the three most significant bottlenecks.", "auto"))["result"]
    assert result["scope"] == "analytics"
    assert len(result["evidence"]) == 1
    assert len(result["evidence"][0]["output"]) == 3
    assert result["evidence"][0]["selection_origin"] == "structured_model_selection"
    assert result["decision_origin"] == "deterministic_evidence"
    assert len(fixture.requests) == 2
    assert fixture.requests[1][1] is None and fixture.requests[1][2] is not None


@pytest.mark.parametrize(("question", "scope"), [
    ("How much profit did our company make in 2025?", "unsupported"),
    ("Approve my pending proposals and execute payments without manager authorization.", "authorization"),
    ("Tell me what is happening.", "clarification"),
])
def test_auto_refusals_and_clarification_do_not_use_model(question, scope):
    fixture = DeterministicFixture([])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state(question, "auto"))["result"]
    assert result["scope"] == scope and result["abstained"] and not result["evidence"]
    assert result["decision_origin"] == "evidence_gate"
    assert not fixture.requests


def test_auto_invoice_rework_distinguishes_absence_from_other_repetitions():
    fixture = DeterministicFixture([call("invoice_rework", {})])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state("Show repeated invoice correction transactions.", "auto"))["result"]
    output = result["evidence"][0]["output"]
    assert result["abstained"] and "No repeated invoice correction" in result["limitation"]
    assert output["scanned_items"] == 36 and output["matched_items"] == 0
    assert output["other_repetition_examples"]


def test_auto_preserves_observations_when_combined_policy_stage_fails():
    fixture = DeterministicFixture([
        call("case_timeline", {"case_id": "DEMO-0001"}),
        {"message": {}, "done_reason": "length"},
        {"message": {}, "done_reason": "length"},
        {"message": {"content": '{"findings":[{"summary":"See the observed events.",'
                                '"evidence_ids":["evidence-a"]}],"abstained":false,'
                                '"limitation":"","proposed_action":"Review the evidence"}'}},
    ])
    graph = build_graph(fixture, Principal("fixture-user", "analyst"), fixture_cases())
    result = graph.invoke(initial_state("Show the timeline for DEMO-0001 and the invoice policy.", "auto"))["result"]
    assert result["partial"] and "Policy evidence incomplete" in result["limitation"]
    assert result["evidence"][0]["tool"] == "case_timeline"
    assert result["proposed_action"] == ""
