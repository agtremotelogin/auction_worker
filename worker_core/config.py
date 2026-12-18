"""Configuration settings for Stateless Workers (ZERO database credentials or DSN)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    """Worker settings loaded from environment variables or `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Temporal Cloud connection
    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_api_key: str | None = None
    temporal_tls_enabled: bool = True
    temporal_tls_cert_path: str | None = None
    temporal_tls_key_path: str | None = None

    # Master FastAPI Data-Plane URL (NO direct DB access)
    master_api_url: str = "http://localhost:8000"
    # TODO: Send Bearer token when Master API auth is enabled
    master_api_token: str | None = None

    # Concurrency & Universal BatchFlusher thresholds (500 rows OR 5 minutes OR End of Task)
    worker_max_concurrent_activities: int = 2
    ingest_batch_size: int = 500
    ingest_flush_interval_sec: int = 300

    # Selenium / Chrome settings
    headless: bool = False
    chrome_binary_path: str | None = None
    chromedriver_path: str | None = None

    # Base folder containing Scripts/ and AllDataScript/
    worker_root_dir: Path = Path(__file__).resolve().parent.parent


def get_worker_settings() -> WorkerSettings:
    """Return a loaded WorkerSettings instance."""
    return WorkerSettings()
