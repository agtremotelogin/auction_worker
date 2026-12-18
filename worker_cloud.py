"""Stateless Worker VM entrypoint strictly for Cloud Search (`worker-cloud`)."""

from __future__ import annotations

import asyncio

from worker_core.runner import run_worker

if __name__ == "__main__":
    asyncio.run(run_worker("cloud"))
