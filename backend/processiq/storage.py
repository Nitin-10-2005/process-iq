"""Typed Parquet export and parameterized DuckDB search. Dependency loaded lazily."""
import os
import uuid
from pathlib import Path

from .domain import Case


def export_parquet(cases: list[Case], destination: Path):
    import duckdb
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.tmp")
    try:
        with duckdb.connect() as connection:
            connection.execute("CREATE TABLE events (case_id VARCHAR, activity VARCHAR, occurred_at TIMESTAMPTZ, resource VARCHAR, source_index INTEGER, category VARCHAR, company VARCHAR)")
            # Bounded batches avoid a second in-memory copy of the entire sample.
            batch = []
            for case in cases:
                for event in case.ordered:
                    batch.append((case.case_id, event.activity, event.timestamp, event.resource,
                                  event.source_index, case.attributes.get("Item Category", "Unknown"),
                                  case.attributes.get("Company", "Unknown")))
                    if len(batch) >= 2000:
                        connection.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", batch)
                        batch.clear()
            if batch:
                connection.executemany("INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)", batch)
            connection.execute("COPY events TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(temporary)])
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def search_parquet(path: Path, query: str, limit=50):
    import duckdb
    with duckdb.connect() as connection:
        return connection.execute(
            "SELECT case_id, count(*) AS events, min(occurred_at) AS first_seen, max(occurred_at) AS last_seen FROM read_parquet(?) WHERE contains(lower(case_id), lower(?)) GROUP BY case_id ORDER BY case_id LIMIT ?",
            [str(path), query, limit]).fetchall()
