"""Configuration settings for Stateless Workers (ZERO database credentials or DSN)."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    """Worker settings loaded from environment variables or `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Temporal Cloud connection
    # Secrets are SecretStr: printing the settings (logs, errors) shows ********** instead.
    temporal_address: str = "localhost:7233"
    temporal_namespace: str = "default"
    temporal_api_key: SecretStr | None = None
    temporal_tls_enabled: bool = True
    temporal_tls_cert_path: str | None = None
    temporal_tls_key_path: str | None = None

    # Master FastAPI Data-Plane URL (NO direct DB access)
    master_api_url: str = "http://localhost:8000"
    # TODO: Send Bearer token when Master API auth is enabled
    master_api_token: SecretStr | None = None

    # Concurrency & Universal BatchFlusher thresholds (500 rows OR 5 minutes OR End of Task)
    worker_max_concurrent_activities: int = 2
    ingest_batch_size: int = 500
    ingest_flush_interval_sec: int = 300
    # How long to keep retrying the Master API when it (or its DB) is down before the job fails.
    # Repeats are safe: keyword rows are update-or-insert and the API skips re-sent All Data/Cloud rows.
    ingest_retry_seconds: int = Field(default=300, ge=0)
    # On stop (systemd stop / Ctrl+C): seconds running jobs may still finish before they are handed
    # back to Temporal (run again on another worker after ~15 s). Keep below systemd TimeoutStopSec.
    worker_shutdown_grace_sec: int = Field(default=10, ge=0)

    # Selenium / Chrome settings
    headless: bool = False
    chrome_binary_path: str | None = None
    chromedriver_path: str | None = None

    # Base folder containing Scripts/ and AllDataScript/
    worker_root_dir: Path = Path(__file__).resolve().parent.parent

    # Lot images, like legacy: scripts download to <image_dir>/raw/<site>_<lot>_<sec>.jpg; new
    # keyword lots are then renamed to <image_dir>/processed/<Lot_Id>.jpg. Default <worker_root_dir>/data.
    image_dir: Path | None = None

    # When a script fails, save a screenshot + the page HTML (default <log dir>/failures/<date>/).
    # Kept this many days; 0 turns it off.
    failure_capture_dir: Path | None = None
    failure_capture_days: int = Field(default=7, ge=0)

    # Site engine: a site with a settings file in <site_configs_dir>/<keyword|alldata>/<script>.toml
    # is scraped by the engine instead of its legacy script. Default <worker_root_dir>/site_configs.
    # SITE_ENGINE_ENABLED=false = always use the legacy scripts (emergency switch).
    site_configs_dir: Path | None = None
    site_engine_enabled: bool = True

    # Per-VM rotating worker logs (defaults to <worker_root_dir>/logs)
    worker_log_dir: Path | None = None
    worker_log_max_bytes: int = Field(default=10 * 1024 * 1024, gt=0)
    worker_log_backup_count: int = Field(default=10, ge=1)


def get_worker_settings() -> WorkerSettings:
    """Return a loaded WorkerSettings instance."""
    return WorkerSettings()
