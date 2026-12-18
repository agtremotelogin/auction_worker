"""Shared Temporal Worker bootstrapper bound strictly to one pipeline queue."""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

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
        )
        await worker.run()
