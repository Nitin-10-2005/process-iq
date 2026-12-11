"""These require installed dependencies; offline checks do not count them as passed."""
import tempfile
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient
from processiq.api import app


def test_api_search_pagination_and_timeline():
    with TestClient(app) as client:
        assert client.get('/api/v1/readiness').json()['cases'] == 36
        response = client.get('/api/v1/cases', params={'q': 'DEMO-000', 'limit': 2}).json()
        assert response['total'] == 9
        assert len(response['items']) == 2
        assert client.get('/api/v1/cases/DEMO-0001').json()['events']
        assert client.get('/api/v1/cases/missing').status_code == 404
        assert client.get('/api/v1/cases?limit=1000').status_code == 422
        assert client.get('/api/v1/analytics').json()['metadata']['provenance'] == 'synthetic'
        assert client.get('/api/v1/health', headers={'host': 'evil.example'}).status_code == 403


def test_parquet_roundtrip_and_search_injection():
    pytest.importorskip('duckdb')
    from processiq.ingestion import ingest_xes
    from processiq.storage import export_parquet, search_parquet
    cases, _ = ingest_xes(Path('data/fixtures/procurement.xes'))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / 'events.parquet'
        export_parquet(cases, path)
        assert len(search_parquet(path, 'DEMO-0001')) == 1
        assert search_parquet(path, "' OR 1=1 --") == []
