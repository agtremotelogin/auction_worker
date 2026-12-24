"""Local rotating file logging and per-activity context for worker VMs."""

from __future__ import annotations

import contextvars
import functools
import logging
import logging.handlers
import os
import sys
from pathlib import Path
from typing import Any, Callable

from worker_core.config import WorkerSettings

_CONTEXT: contextvars.ContextVar[dict[str, str]] = contextvars.ContextVar(
    "auction_worker_log_context", default={}
)
_CONTEXT_FIELDS = ("pipeline", "run_id", "site", "keyword", "attempt", "target_url")


class WorkerContextFilter(logging.Filter):
    """Add activity context fields to every log record, including third-party logs."""

    def __init__(self, default_pipeline: str) -> None:
        super().__init__()
        self.default_pipeline = default_pipeline

    def filter(self, record: logging.LogRecord) -> bool:
        context = _CONTEXT.get()
        for field in _CONTEXT_FIELDS:
            if not hasattr(record, field):
                fallback = self.default_pipeline if field == "pipeline" else "-"
                setattr(record, field, context.get(field, fallback))
        return True


def bind_worker_log_context(**fields: Any) -> contextvars.Token[dict[str, str]]:
    """Set context fields for the current activity thread and return its reset token."""
    context = {key: str(value) if value not in (None, "") else "-" for key, value in fields.items()}
    return _CONTEXT.set(context)


def update_worker_log_context(**fields: Any) -> None:
    """Update selected fields, for example the last URL observed by a driver."""
    context = dict(_CONTEXT.get())
    context.update({key: str(value) if value not in (None, "") else "-" for key, value in fields.items()})
    _CONTEXT.set(context)


def reset_worker_log_context(token: contextvars.Token[dict[str, str]]) -> None:
    """Restore the context that was active before the current activity."""
    _CONTEXT.reset(token)


def log_worker_activity(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Log activity lifecycle and bind task identity for all logs emitted inside it."""
    @functools.wraps(fn)
    def wrapped(self: Any, task: Any, *args: Any, **kwargs: Any) -> Any:
        token = bind_worker_log_context(
            pipeline=getattr(task, "pipeline", getattr(self, "allowed_pipeline", "-")),
            run_id=getattr(task, "run_id", "-"),
            site=getattr(task, "site_name", "-"),
            keyword=getattr(task, "keyword", None),
            attempt=_get_activity_attempt(),
            target_url=getattr(task, "site_link_url", None),
        )
        activity_name = fn.__name__
        logger = logging.getLogger(fn.__module__)
        logger.info("Worker activity started | activity=%s", activity_name)
        try:
            result = fn(self, task, *args, **kwargs)
            logger.info(
                "Worker activity completed | activity=%s status=%s raw=%s filtered=%s "
                "inserted=%s batches=%s discovered_urls=%s",
                activity_name,
                getattr(result, "status", "completed"),
                getattr(result, "raw_count", "-"),
                getattr(result, "filtered_count", "-"),
                getattr(result, "inserted_count", "-"),
                getattr(result, "batches_sent", "-"),
                len(getattr(result, "urls", [])),
            )
            return result
        except Exception as exc:
            if type(exc).__name__ == "CancelledError":
                logger.info("Worker activity cancelled | activity=%s", activity_name)
            else:
                logger.error(
                    "Worker activity exited with error | activity=%s error_type=%s",
                    activity_name,
                    type(exc).__name__,
                )
            raise
        finally:
            reset_worker_log_context(token)

    return wrapped


def _get_activity_attempt() -> str:
    """Read Temporal attempt number without requiring a live activity context."""
    try:
        from temporalio import activity

        if activity.in_activity():
            return str(activity.info().attempt)
    except Exception:
        pass
    return "1"


_MAX_LOG_SLOTS = 100
_CLAIMED_SLOTS: dict[str, tuple[int, Any]] = {}  # "<dir>|<pipeline>" -> (slot, open lock file)


def _try_lock(lock_file: Any) -> bool:
    """Take an exclusive, non-blocking lock; the OS frees it when this process ends."""
    try:
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def claim_log_slot(log_dir: Path, pipeline: str) -> int:
    """Give this worker process its own log number: 1 for the first worker running, then 2, 3...

    Several workers of one pipeline on one VM must not share a rotating log file (rotation by one
    worker would lose or misplace the others' lines). A stopped or crashed worker frees its number,
    so a restart reuses it and log files do not pile up.
    """
    key = f"{log_dir.resolve()}|{pipeline}"
    if key in _CLAIMED_SLOTS:  # logging set up again in the same process: keep the same file
        return _CLAIMED_SLOTS[key][0]
    for slot in range(1, _MAX_LOG_SLOTS + 1):
        lock_file = open(log_dir / f".worker-{pipeline}-{slot}.lock", "a+b")  # noqa: SIM115 - held open
        if _try_lock(lock_file):
            _CLAIMED_SLOTS[key] = (slot, lock_file)  # keep it open: closing it frees the number
            return slot
        lock_file.close()
    return os.getpid()  # more than 100 workers on one VM: fall back to a unique number


def configure_worker_logging(pipeline: str, settings: WorkerSettings) -> Path:
    """Configure console and bounded rotating file logs for one worker process.

    Each worker on the VM gets its own file: logs/worker-<pipeline>-1.log, -2.log, ...
    """
    log_dir = Path(settings.worker_log_dir or settings.worker_root_dir / "logs").expanduser()
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / f"worker-{pipeline}-{claim_log_slot(log_dir, pipeline)}.log"

    root = logging.getLogger()
    root.setLevel(logging.INFO)

    # Avoid duplicate handlers if a worker is restarted within the same Python process.
    for handler in list(root.handlers):
        if getattr(handler, "_auction_worker_handler", False):
            root.removeHandler(handler)
            handler.close()

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s "
        "[pipeline=%(pipeline)s run_id=%(run_id)s site=%(site)s "
        "keyword=%(keyword)s attempt=%(attempt)s url=%(target_url)s] %(message)s"
    )
    context_filter = WorkerContextFilter(default_pipeline=pipeline)

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(context_filter)
    console._auction_worker_handler = True  # type: ignore[attr-defined]
    root.addHandler(console)

    file_handler = logging.handlers.RotatingFileHandler(
        log_path,
        maxBytes=settings.worker_log_max_bytes,
        backupCount=settings.worker_log_backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(context_filter)
    file_handler._auction_worker_handler = True  # type: ignore[attr-defined]
    root.addHandler(file_handler)

    return log_path
