"""Temporal Cloud / local Temporal connection helper for Stateless Worker processes."""

from __future__ import annotations

from pathlib import Path

from temporalio.client import Client, TLSConfig

from worker_core.config import WorkerSettings


def build_tls_config(settings: WorkerSettings) -> bool | TLSConfig:
    """Build Temporal TLS settings supporting API key TLS, mTLS, or plaintext local dev."""
    if not settings.temporal_tls_enabled:
        return False

    if settings.temporal_tls_cert_path and settings.temporal_tls_key_path:
        client_cert = Path(settings.temporal_tls_cert_path).read_bytes()
        client_key = Path(settings.temporal_tls_key_path).read_bytes()
        return TLSConfig(client_cert=client_cert, client_private_key=client_key)

    return True


async def connect_temporal_client(settings: WorkerSettings) -> Client:
    """Connect to Temporal Cloud (or local Temporal Server) using WorkerSettings."""
    tls_cfg = build_tls_config(settings)
    return await Client.connect(
        settings.temporal_address,
        namespace=settings.temporal_namespace,
        api_key=settings.temporal_api_key.get_secret_value() if settings.temporal_api_key else None,
        tls=tls_cfg,
    )
