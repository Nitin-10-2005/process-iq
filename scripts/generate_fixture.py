"""Independent fictional data; never claims to reproduce BPI observations."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, ElementTree

root = Element("log", {"xes.version": "1.0", "xmlns": "http://www.xes-standard.org/"})
for index in range(36):
    trace = SubElement(root, "trace")
    for key, value in {"concept:name": f"DEMO-{index + 1:04d}",
                       "Item Category": ["Standard", "Subcontracting", "Consignment"][index % 3],
                       "Company": ["North Works", "South Works"][index % 2]}.items():
        SubElement(trace, "string", key=key, value=value)
    activities = ["Create Purchase Order Item", "Record Goods Receipt", "Record Invoice Receipt", "Clear Invoice"]
    if index % 7 == 0:
        activities.insert(2, "Record Goods Receipt")
    if index % 11 == 0:
        activities.remove("Record Invoice Receipt")
    timestamp = datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=index)
    for step, activity in enumerate(activities):
        timestamp += timedelta(hours=(index % 5 + 1) * (step + 1) * 3)
        event = SubElement(trace, "event")
        SubElement(event, "string", key="concept:name", value=activity)
        SubElement(event, "date", key="time:timestamp", value=timestamp.isoformat())
        SubElement(event, "string", key="org:resource", value=f"Fictional team {step % 3 + 1}")
path = Path(__file__).resolve().parents[1] / "data/fixtures/procurement.xes"
ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
print(path)
