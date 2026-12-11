"""Streaming XES ingestion with deterministic, bounded, whole-case sampling."""
import gzip
import hashlib
import heapq
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from xml.etree.ElementTree import iterparse

from .domain import Case, Event

PROFILES = {"smoke": 100, "development": 2500, "expanded": 25000}
MAX_TRACE_EVENTS = 100000
MAX_XML_BYTES = 4 * 1024**3


@dataclass
class QualityReport:
    traces_seen: int = 0
    valid_cases: int = 0
    selected_cases: int = 0
    events_seen: int = 0
    errors: Counter = field(default_factory=Counter)
    warnings: Counter = field(default_factory=Counter)

    def to_dict(self):
        return {**vars(self), "errors": dict(self.errors), "warnings": dict(self.warnings)}


class SafeStream:
    """Reject DTD/entity declarations, including declarations split across reads."""
    def __init__(self, stream):
        self.stream = stream
        self.tail = b""
        self.total = 0

    def read(self, size=-1):
        data = self.stream.read(size)
        self.total += len(data)
        if self.total > MAX_XML_BYTES:
            raise ValueError("Uncompressed XML exceeds ingestion limit")
        scanned = (self.tail + data).upper()
        # XES imports accept UTF-8 only, so alternate encodings cannot hide declarations.
        if b"\x00" in scanned or b"<!DOCTYPE" in scanned or b"<!ENTITY" in scanned:
            raise ValueError("Unsafe or unsupported XML encoding/declaration")
        self.tail = scanned[-16:]
        return data


def local_tag(element):
    return element.tag.rsplit("}", 1)[-1]


def attributes(element):
    return {node.attrib["key"]: node.attrib.get("value", "")
            for node in element if "key" in node.attrib and local_tag(node) != "event"}


def parse_trace(trace, report):
    attrs = attributes(trace)
    case_id = attrs.pop("concept:name", "").strip()
    events = []
    nodes = [node for node in trace if local_tag(node) == "event"]
    report.events_seen += len(nodes)
    if len(nodes) > MAX_TRACE_EVENTS:
        raise ValueError("Trace exceeds event limit")
    for index, node in enumerate(nodes):
        values = attributes(node)
        try:
            timestamp = datetime.fromisoformat(values["time:timestamp"].replace("Z", "+00:00"))
            events.append(Event(values["concept:name"], timestamp,
                                values.get("org:resource", "Unknown"), index))
        except (KeyError, ValueError) as exc:
            raise ValueError("Missing/invalid activity or timezone-aware timestamp") from exc
    case = Case(case_id, attrs, tuple(events))
    if tuple(events) != case.ordered:
        report.warnings["source_events_out_of_order"] += 1
    if len({(e.activity, e.timestamp, e.resource) for e in events}) < len(events):
        report.warnings["duplicate_events_preserved"] += 1
    return case


def checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ingest_xes(path: Path, profile="smoke") -> tuple[list[Case], QualityReport]:
    """Bottom-K SHA256 ranks keep selection independent of source trace order.

    Invalid traces are rejected whole. Duplicate case IDs fail ingestion because
    silently merging or dropping them changes process semantics. Memory consists
    of the sample, current trace, and a set of seen IDs (not the entire XML tree).
    """
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    report = QualityReport()
    seen = set()
    selected = []
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as raw:
        parser = iterparse(SafeStream(raw), events=("start", "end"))
        _, root = next(parser)
        if local_tag(root) != "log":
            raise ValueError("Expected an XES log root")
        trace_events = 0
        for phase, element in parser:
            if phase == "start" and local_tag(element) == "trace":
                trace_events = 0
            if phase == "end" and local_tag(element) == "event":
                trace_events += 1
                if trace_events > MAX_TRACE_EVENTS:
                    raise ValueError("Trace exceeds event limit")
            if phase != "end" or local_tag(element) != "trace":
                continue
            report.traces_seen += 1
            try:
                case = parse_trace(element, report)
            except ValueError:
                report.errors["invalid_trace"] += 1
            else:
                if case.case_id in seen:
                    raise ValueError(f"Duplicate case identifier: {case.case_id}")
                seen.add(case.case_id)
                report.valid_cases += 1
                rank = int(hashlib.sha256(case.case_id.encode()).hexdigest(), 16)
                entry = (-rank, case.case_id, case)
                if len(selected) < PROFILES[profile]:
                    heapq.heappush(selected, entry)
                elif entry[:2] > selected[0][:2]:
                    heapq.heapreplace(selected, entry)
            element.clear()
            root.clear()
    report.selected_cases = len(selected)
    return sorted((entry[2] for entry in selected), key=lambda case: case.case_id), report
