"""Deterministic calculations. Durations represent observed spans, not completion."""
from collections import Counter, defaultdict
from datetime import UTC
from itertools import pairwise
from statistics import mean

from .domain import Case


def percentile(values, fraction):
    if not values:
        return 0.0
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def compliance(case: Case):
    activities = [event.activity for event in case.ordered]
    findings = []
    # Screening heuristics only: applicability depends on each item's procurement flow.
    if "Clear Invoice" in activities and "Record Invoice Receipt" not in activities:
        findings.append({"rule": "invoice_evidence_missing", "severity": "review",
                         "detail": "Clear Invoice observed without Record Invoice Receipt in this trace."})
    if ("Clear Invoice" in activities and "Record Invoice Receipt" in activities
            and activities.index("Clear Invoice") < activities.index("Record Invoice Receipt")):
        findings.append({"rule": "invoice_order", "severity": "review",
                         "detail": "First clearing precedes first invoice receipt."})
    repeated = {activity: count for activity, count in Counter(activities).items() if count > 1}
    if repeated:
        findings.append({"rule": "repeated_activity", "severity": "review", "detail": str(repeated)})
    return findings


def case_summary(case):
    return {"case_id": case.case_id, "event_count": len(case.events),
            "observed_hours": round(case.observed_hours, 3),
            "category": case.attributes.get("Item Category", "Unknown"),
            "company": case.attributes.get("Company", "Unknown"),
            "first_activity": case.ordered[0].activity, "last_activity": case.ordered[-1].activity,
            "finding_count": len(compliance(case))}


def calculate(cases: list[Case]):
    edges = defaultdict(list)
    variants = Counter()
    nodes = Counter()
    categories = defaultdict(list)
    organizations = defaultdict(list)
    start_dates = Counter()
    durations = []
    rework = 0
    findings = []
    for case in cases:
        ordered = case.ordered
        start_dates[ordered[0].timestamp.astimezone(UTC).date().isoformat()] += 1
        sequence = tuple(event.activity for event in ordered)
        variants[sequence] += 1
        nodes.update(sequence)
        durations.append(case.observed_hours)
        categories[case.attributes.get("Item Category", "Unknown")].append(case.observed_hours)
        organizations[case.attributes.get("Company", "Unknown")].append(case.observed_hours)
        rework += int(len(set(sequence)) < len(sequence))
        for left, right in pairwise(ordered):
            edges[(left.activity, right.activity)].append(
                (right.timestamp - left.timestamp).total_seconds() / 3600)
        findings.extend({"case_id": case.case_id, **finding} for finding in compliance(case))
    edge_rows = [{"source": key[0], "target": key[1], "count": len(values),
                  "mean_hours": round(mean(values), 3),
                  "p90_hours": round(percentile(values, .9), 3)} for key, values in edges.items()]
    def compare(groups):
        return [{"name": key, "cases": len(values), "median_hours": round(percentile(values, .5), 3)}
                for key, values in sorted(groups.items())]
    return {"kpis": {"cases": len(cases), "events": sum(nodes.values()), "variants": len(variants),
                      "median_observed_hours": round(percentile(durations, .5), 3),
                      "p90_observed_hours": round(percentile(durations, .9), 3),
                      "rework_cases": rework, "review_findings": len(findings)},
            "duration_distribution": [{"case_id": case.case_id, "hours": round(case.observed_hours, 3)}
                                      for case in cases],
            "nodes": [{"activity": key, "count": value} for key, value in sorted(nodes.items())],
            "edges": sorted(edge_rows, key=lambda row: (-row["mean_hours"], row["source"], row["target"])),
            "variants": [{"activities": list(key), "count": count}
                         for key, count in sorted(variants.items(), key=lambda row: (-row[1], row[0]))],
            "categories": compare(categories), "organizations": compare(organizations), "findings": findings,
            "start_dates": [{"date": date, "items": count} for date, count in sorted(start_dates.items())],
            "interpretation": "Purchase-order item traces. Observed spans are not confirmed completion; transition gaps are not causal evidence. Findings are screening heuristics."}
