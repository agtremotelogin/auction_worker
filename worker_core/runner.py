"""Shared Temporal Worker bootstrapper bound strictly to one pipeline queue."""

from __future__ import annotations

import asyncio
import logging
import signal
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from temporalio.worker import Worker

from worker_core.activities import WorkerActivities
from worker_core.config import WorkerSettings, get_worker_settings
from worker_core.contracts import PIPELINE_WORKER_QUEUES, PipelineKind
from worker_core.temporal_client import connect_temporal_client
from worker_core.worker_logging import configure_worker_logging

logger = logging.getLogger(__name__)


async def run_worker(pipeline: PipelineKind, settings: WorkerSettings | None = None) -> None:
    """Start a stateless Temporal Worker strictly serving `pipeline`."""
    cfg = settings or get_worker_settings()
    log_path = configure_worker_logging(pipeline, cfg)
    task_queue = PIPELINE_WORKER_QUEUES[pipeline]

    client = await connect_temporal_client(cfg)
    activities = WorkerActivities(allowed_pipeline=pipeline, settings=cfg)

    logger.info(
        "Starting stateless worker | pipeline=%s queue=%s max_concurrent=%d log_file=%s",
        pipeline,
        task_queue,
        cfg.worker_max_concurrent_activities,
        log_path,
    )

    with ThreadPoolExecutor(max_workers=cfg.worker_max_concurrent_activities) as executor:
        worker = Worker(
            client,
            task_queue=task_queue,
            activities=[activities.discover_sub_links, activities.execute_scrape_unit],
            activity_executor=executor,
            max_concurrent_activities=cfg.worker_max_concurrent_activities,
            graceful_shutdown_timeout=timedelta(seconds=cfg.worker_shutdown_grace_sec),
        )
        await run_until_stopped(worker, cfg.worker_shutdown_grace_sec)


# SIGTERM = systemd stop / restart, SIGINT = Ctrl+C, SIGBREAK = Ctrl+Break (Windows only).
_STOP_SIGNALS = tuple(s for s in (getattr(signal, n, None) for n in ("SIGTERM", "SIGINT", "SIGBREAK")) if s is not None)


async def run_until_stopped(worker: Worker, grace_sec: int) -> None:
    """Run the worker until a stop signal, then shut down politely.

    Stop taking new jobs, let running jobs finish for `grace_sec`, then cancel them; a job cancelled
    this way hands itself back to Temporal (see activities), which runs it again on another worker
    after the normal retry wait instead of after the 15-minute heartbeat timeout. Chrome is closed by
    each job's cleanup. A second stop signal kills the process at once.
    """
    loop = asyncio.get_running_loop()
    stop = asyncio.Event()

    def request_stop(signum: int, _frame: object = None) -> None:
        logger.warning(
            "Stop signal %s: no new jobs; running jobs get %ds to finish, then are handed back to Temporal",
            signal.Signals(signum).name,
            grace_sec,
        )
        for sig in _STOP_SIGNALS:  # a second signal = stop now (default action)
            signal.signal(sig, signal.SIG_DFL)
        loop.call_soon_threadsafe(stop.set)

    for sig in _STOP_SIGNALS:
        signal.signal(sig, request_stop)

    run_task = asyncio.create_task(worker.run())
    stop_task = asyncio.create_task(stop.wait())
    try:
        done, _ = await asyncio.wait({run_task, stop_task}, return_when=asyncio.FIRST_COMPLETED)
        if run_task not in done:
            await worker.shutdown()  # waits for running jobs to finish or hand themselves back
            logger.info("Worker stopped cleanly")
    finally:
        stop_task.cancel()
    await run_task  # re-raise a worker error, if any
