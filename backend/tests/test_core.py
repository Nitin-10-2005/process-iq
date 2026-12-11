"""Offline regression suite against hand-calculated cases and hostile XML."""
import gzip
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree.ElementTree import Element, ElementTree, SubElement

from processiq.analytics import calculate, compliance, percentile
from processiq.domain import Case, Event
from processiq.ingestion import PROFILES, SafeStream, ingest_xes

ROOT = Path(__file__).resolve().parents[2]


def write_log(path, ids, invalid=False):
    root = Element("log")
    for identifier in ids:
        trace = SubElement(root, "trace")
        SubElement(trace, "string", key="concept:name", value=identifier)
        for index in range(3):
            event = SubElement(trace, "event")
            SubElement(event, "string", key="concept:name", value=f"Activity {index}")
            SubElement(event, "date", key="time:timestamp", value=("bad" if invalid else f"2026-01-0{index+1}T00:00:00Z"))
    ElementTree(root).write(path, encoding="utf-8")


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name) / "log.xes"

    def test_fixture_reference_totals(self):
        cases, quality = ingest_xes(ROOT / "data/fixtures/procurement.xes")
        result = calculate(cases)
        self.assertEqual(len(cases), 36)
        self.assertEqual(quality.events_seen, 146)
        self.assertEqual(result["kpis"]["rework_cases"], 6)
        self.assertEqual(result["kpis"]["review_findings"], 10)
        self.assertEqual(sum(v["count"] for v in result["variants"]), 36)
        self.assertEqual(sum(e["count"] for e in result["edges"]), 110)

    def test_whole_case_sample_is_order_independent(self):
        ids = [f"PO-{index}" for index in range(160)]
        write_log(self.path, ids)
        cases, report = ingest_xes(self.path)
        write_log(self.path, reversed(ids))
        other, _ = ingest_xes(self.path)
        self.assertEqual([c.case_id for c in cases], [c.case_id for c in other])
        self.assertEqual(len(cases), PROFILES["smoke"])
        self.assertTrue(all(len(c.events) == 3 for c in cases))
        self.assertEqual(report.valid_cases, 160)

    def test_invalid_trace_rejected_whole(self):
        write_log(self.path, ["invalid"], invalid=True)
        cases, quality = ingest_xes(self.path)
        self.assertEqual(cases, [])
        self.assertEqual(quality.errors["invalid_trace"], 1)

    def test_duplicate_case_id_is_error(self):
        write_log(self.path, ["same", "same"])
        with self.assertRaisesRegex(ValueError, "Duplicate case"):
            ingest_xes(self.path)

    def test_dtd_is_rejected(self):
        self.path.write_text('<!DOCTYPE log [<!ENTITY x "boom">]><log/>')
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            ingest_xes(self.path)

    def test_split_entity_declaration_is_rejected(self):
        import io
        stream = SafeStream(io.BytesIO(b'<!DOCTYPE log><log/>'))
        stream.read(5)
        with self.assertRaises(ValueError):
            stream.read(10)

    def test_utf16_is_rejected(self):
        self.path.write_bytes('<log/>'.encode('utf-16'))
        with self.assertRaises(ValueError):
            ingest_xes(self.path)

    def test_gzip_matches_plain(self):
        write_log(self.path, ["one"])
        zipped = self.path.with_suffix(".xes.gz")
        with gzip.open(zipped, "wb") as stream:
            stream.write(self.path.read_bytes())
        self.assertEqual(ingest_xes(self.path), ingest_xes(zipped))

    def test_observed_duration_and_transition_math(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        case = Case("item", {}, (Event("B", start + timedelta(hours=5), source_index=1),
                                  Event("A", start, source_index=0),
                                  Event("B", start + timedelta(hours=9), source_index=2)))
        data = calculate([case])
        self.assertEqual(case.observed_hours, 9)
        self.assertEqual(data["edges"][0]["mean_hours"], 5)
        self.assertEqual(data["kpis"]["rework_cases"], 1)
        self.assertEqual(data["variants"][0]["activities"], ["A", "B", "B"])

    def test_naive_timestamp_rejected(self):
        with self.assertRaises(ValueError):
            Event("A", datetime(2026, 1, 1))

    def test_empty_analytics_and_interpolation(self):
        self.assertEqual(calculate([])["kpis"]["cases"], 0)
        self.assertEqual(percentile([0, 10], .9), 9)

    def test_equal_time_preserves_source_order(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        case = Case("tie", {}, (Event("Z", start, source_index=0), Event("A", start, source_index=1)))
        self.assertEqual([e.activity for e in case.ordered], ["Z", "A"])

    def test_missing_receipt_is_review_not_confirmed_violation(self):
        case = Case("x", {}, (Event("Clear Invoice", datetime(2026, 1, 1, tzinfo=timezone.utc)),))
        self.assertEqual(compliance(case)[0]["severity"], "review")

    def test_malformed_xml_fails(self):
        self.path.write_text('<log><trace>')
        from xml.etree.ElementTree import ParseError
        with self.assertRaises(ParseError):
            ingest_xes(self.path)


if __name__ == "__main__":
    unittest.main()
