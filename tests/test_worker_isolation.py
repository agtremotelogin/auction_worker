"""Verify Chunk 1 Worker isolation: zero DB dependencies, zero DB config fields."""

from pathlib import Path

from worker_core.config import WorkerSettings
from worker_core.contracts import CONTRACT_VERSION, PIPELINE_WORKER_QUEUES


def test_worker_has_zero_db_dependencies():
    req = (Path(__file__).resolve().parents[1] / "requirements.txt").read_text(encoding="utf-8").lower()
    for forbidden in ("psycopg", "sqlalchemy", "pyodbc", "pymssql", "mysql"):
        assert forbidden not in req


def test_worker_settings_has_no_db_fields():
    settings = WorkerSettings(_env_file=None)
    fields = set(type(settings).model_fields.keys())
    assert "postgres_dsn" not in fields
    assert "database_url" not in fields
    assert settings.ingest_batch_size == 500
    assert settings.ingest_flush_interval_sec == 300
    assert CONTRACT_VERSION == "1.0"
    assert set(PIPELINE_WORKER_QUEUES.keys()) == {"keyword", "alldata", "cloud"}
