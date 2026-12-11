"""Validated domain objects; no database or web framework dependency."""
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Event:
    activity: str
    timestamp: datetime
    resource: str = "Unknown"
    source_index: int = 0

    def __post_init__(self):
        if not self.activity.strip():
            raise ValueError("Activity is required")
        if self.timestamp.tzinfo is None or self.timestamp.utcoffset() is None:
            raise ValueError("Timestamp must have a timezone")


@dataclass(frozen=True)
class Case:
    case_id: str
    attributes: dict[str, str]
    events: tuple[Event, ...]

    def __post_init__(self):
        if not self.case_id.strip() or not self.events:
            raise ValueError("Case identifier and at least one event are required")

    @property
    def ordered(self) -> tuple[Event, ...]:
        return tuple(sorted(self.events, key=lambda event: (event.timestamp, event.source_index)))

    @property
    def observed_hours(self) -> float:
        ordered = self.ordered
        return (ordered[-1].timestamp - ordered[0].timestamp).total_seconds() / 3600
