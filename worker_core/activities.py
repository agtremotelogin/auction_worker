"""Temporal worker activities with strict pipeline isolation and step-level failure capture."""

from __future__ import annotations

import dataclasses
import logging
import socket
import traceback as tb_mod
from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError, CancelledError

logger = logging.getLogger(__name__)

from worker_core.config import WorkerSettings
from worker_core.contracts import (
    ACTIVITY_DISCOVER_SUB_LINKS,
    ACTIVITY_EXECUTE_SCRAPE_UNIT,
    CONTRACT_VERSION,
    PipelineKind,
    ScrapeUnitResult,
    ScrapeUnitTask,
    StepLogEvent,
    SubLinkDiscoveryResult,
    SubLinkDiscoveryTask,
)
from worker_core.driver_compat import driver_execution_scope, get_driver_state
from worker_core.failure_capture import make_failure_capture
from worker_core.ingest_client import IngestClient, IngestClientError
from worker_core.scraper_adapter import (
    execute_scrape_unit_with_adapter,
    install_runtime_shims,
    load_scraper_callable,
)
from worker_core.worker_logging import log_worker_activity, update_worker_log_context

_EXPECTED_FOLDERS: dict[PipelineKind, str] = {
    "keyword": "Scripts",
    "cloud": "Scripts",
    "alldata": "AllDataScript",
}

_NON_RETRYABLE_TYPES = (
    ModuleNotFoundError,
    AttributeError,
    SyntaxError,
    IndentationError,
    TypeError,
)


def _raise_if_cancelled() -> None:
    """Raise Temporal CancelledError when the in-flight activity is cancelled."""
    if activity.in_activity() and activity.is_cancelled():
        raise CancelledError("Activity cancelled via Temporal")


def _worker_stopping() -> bool:
    """True when THIS worker is shutting down (deploy / restart / Ctrl+C)."""
    try:
        return activity.in_activity() and activity.is_worker_shutdown()
    except RuntimeError:  # no real Temporal activity context (direct calls, tests)
        return False


def _worker_shutdown_error() -> ApplicationError:
    """Retryable: Temporal runs the job again on another worker after the normal retry wait (~15 s)
    instead of waiting for the 15-minute heartbeat timeout. Not a site failure."""
    return ApplicationError(
        "Worker is shutting down; the job is handed back to Temporal to run again",
        type="WorkerShutdown",
        non_retryable=False,
    )


def _handed_back_if_worker_stopping(exc: CancelledError) -> Exception:
    """The error to end a cancelled job with: a cancel from Temporal (UI / workflow) stays a cancel;
    a cancel because this worker is stopping hands the job back."""
    return _worker_shutdown_error() if _worker_stopping() else exc


def _safe_heartbeat(detail: str) -> None:
    """Emit a Temporal activity heartbeat and abort immediately if cancelled."""
    if detail.startswith("nav:"):
        update_worker_log_context(target_url=detail[4:])
    _raise_if_cancelled()
    try:
        if activity.in_activity():
            activity.heartbeat(detail)
            _raise_if_cancelled()
    except CancelledError:
        raise
    except Exception:
        pass


def _current_attempt() -> int:
    try:
        if activity.in_activity():
            return int(activity.info().attempt)
    except Exception:
        pass
    return 1


def _is_non_retryable(exc: Exception) -> bool:
    if isinstance(exc, _NON_RETRYABLE_TYPES):
        return True
    if isinstance(exc, IngestClientError) and "rejected payload" in str(exc):
        return True
    return False


def _compact_error_message(exc: Exception, max_chars: int = 350) -> str:
    """Strip noisy Selenium native C++ backtrace trailers and bound length for Temporal UI."""
    msg = str(exc)
    if "Stacktrace:" in msg:
        msg = msg.split("Stacktrace:", 1)[0].strip()
    msg = " ".join(msg.splitlines()).strip()
    if len(msg) > max_chars:
        return msg[: max_chars - 3] + "..."
    return msg


def _compact_traceback(exc: Exception, max_chars: int = 850) -> str:
    """Build a compact Python traceback ending with the clean error (without C++ Stacktrace noise)."""
    frames = "".join(tb_mod.format_tb(exc.__traceback__))
    clean_tb = f"{frames}{type(exc).__name__}: {_compact_error_message(exc)}"
    if len(clean_tb) <= max_chars:
        return clean_tb
    tail = clean_tb[-(max_chars - 24) :]
    first_nl = tail.find("\n")
    if first_nl != -1 and first_nl < 120:
        tail = tail[first_nl + 1 :]
    return "...[truncated]...\n" + tail


def _build_step_error(
    run_id: str,
    pipeline: PipelineKind,
    site_name: str,
    keyword: str | None,
    step_name: str,
    exc: Exception,
    target_url: str | None = None,
) -> StepLogEvent:
    message = _compact_error_message(exc)
    evidence = getattr(exc, "_worker_evidence", None)
    if evidence:  # screenshot + HTML saved on this worker when the script failed
        message += f" | page saved on {socket.gethostname()}: {evidence}.png/.html"
    return StepLogEvent(
        run_id=run_id,
        pipeline=pipeline,
        site_name=site_name,
        keyword=keyword,
        step_name=step_name,
        status="failed",
        attempt=_current_attempt(),
        target_url=target_url,
        error_type=type(exc).__name__,
        error_message=message,
        traceback=_compact_traceback(exc),
    )


class WorkerActivities:
    """Activity handlers strictly bound to a single pipeline kind."""

    def __init__(self, allowed_pipeline: PipelineKind, settings: WorkerSettings) -> None:
        self.allowed_pipeline = allowed_pipeline
        self.settings = settings

    def _validate_pipeline(self, contract_version: str, pipeline: PipelineKind) -> None:
        if contract_version != CONTRACT_VERSION:
            raise ApplicationError(
                f"Contract version mismatch: worker={CONTRACT_VERSION}, task={contract_version}",
                type="ContractMismatchError",
                non_retryable=True,
            )
        if pipeline != self.allowed_pipeline:
            raise ApplicationError(
                f"Pipeline mismatch: worker is strictly bound to '{self.allowed_pipeline}', "
                f"but received '{pipeline}'",
                type="PipelineMismatchError",
                non_retryable=True,
            )

    @activity.defn(name=ACTIVITY_DISCOVER_SUB_LINKS)
    @log_worker_activity
    def discover_sub_links(self, task: SubLinkDiscoveryTask) -> SubLinkDiscoveryResult:
        """Execute a `multiAuctionLink` sub-script (e.g. `crgllcLinkURL`) to list event URLs."""
        self._validate_pipeline(task.contract_version, task.pipeline)
        _raise_if_cancelled()
        install_runtime_shims(self.settings)
        folder = self.settings.worker_root_dir / "Scripts"

        try:
            capture = make_failure_capture(self.settings, task.site_name, "sub_links")
            with driver_execution_scope(heartbeat_fn=_safe_heartbeat, failure_capture=capture):
                _mod, fn = load_scraper_callable(folder, task.sub_script_name)
                raw_urls = fn([])
                _raise_if_cancelled()
                urls = [str(u).strip() for u in (raw_urls or []) if u and str(u).strip()]
                return SubLinkDiscoveryResult(urls=urls)
        except CancelledError as exc:
            err = _handed_back_if_worker_stopping(exc)
            if err is exc:
                raise
            logger.warning("Worker stopping: sub-link discovery handed back to Temporal | site=%s", task.site_name)
            raise err from None
        except ApplicationError:
            raise
        except Exception as exc:
            if _worker_stopping():  # e.g. Chrome got the stop signal too: not a site failure
                logger.warning("Worker stopping: sub-link discovery handed back (%s) | site=%s", type(exc).__name__, task.site_name)
                raise _worker_shutdown_error() from None
            state = get_driver_state()
            logger.exception(
                "Sub-link discovery failed | site=%s script=%s",
                task.site_name,
                task.sub_script_name,
            )
            step_err = _build_step_error(
                run_id=task.run_id,
                pipeline=task.pipeline,
                site_name=task.site_name,
                keyword=None,
                step_name="sub_links",
                exc=exc,
                target_url=state.last_url if state else None,
            )
            raise ApplicationError(
                f"[{step_err.step_name}] {step_err.error_type}: {step_err.error_message}",
                dataclasses.asdict(step_err),
                type=step_err.error_type or "SubLinkDiscoveryError",
                non_retryable=_is_non_retryable(exc),
            ) from None

    @activity.defn(name=ACTIVITY_EXECUTE_SCRAPE_UNIT)
    @log_worker_activity
    def execute_scrape_unit(self, task: ScrapeUnitTask) -> ScrapeUnitResult:
        """Run one scrape unit, flush batches to Master API, and return lightweight summary."""
        self._validate_pipeline(task.contract_version, task.pipeline)
        expected_folder = _EXPECTED_FOLDERS[self.allowed_pipeline]
        if task.script_folder != expected_folder:
            raise ApplicationError(
                f"Script folder mismatch for pipeline '{self.allowed_pipeline}': "
                f"expected '{expected_folder}', got '{task.script_folder}'",
                type="ScriptFolderMismatchError",
                non_retryable=True,
            )

        api_url = (task.master_api_url or self.settings.master_api_url).rstrip("/")
        last_url_holder: dict[str, str | None] = {"url": task.site_link_url}

        def _heartbeat_and_track(detail: str) -> None:
            if detail.startswith("nav:"):
                last_url_holder["url"] = detail[4:]
            _safe_heartbeat(detail)

        try:
            _raise_if_cancelled()
            with IngestClient(
                api_url,
                retry_for_sec=float(self.settings.ingest_retry_seconds),  # ride out an API/DB restart
                on_wait=_heartbeat_and_track,  # alive for Temporal while waiting; a cancel still stops it
            ) as ingest_client:
                stats = execute_scrape_unit_with_adapter(
                    task=task,
                    settings=self.settings,
                    ingest_client=ingest_client,
                    heartbeat_fn=_heartbeat_and_track,
                )
            return ScrapeUnitResult(
                run_id=task.run_id,
                pipeline=task.pipeline,
                site_id=task.site_id,
                site_name=task.site_name,
                keyword=task.keyword,
                raw_count=stats.raw_count,
                filtered_count=stats.filtered_count,
                inserted_count=stats.inserted_count,
                batches_sent=stats.batches_sent,
                status="completed" if stats.filtered_count > 0 else "no_data",
            )
        except CancelledError as exc:
            err = _handed_back_if_worker_stopping(exc)
            if err is exc:
                raise
            logger.warning(
                "Worker stopping: job handed back to Temporal | site=%s keyword=%s", task.site_name, task.keyword
            )
            raise err from None
        except ApplicationError:
            raise
        except Exception as exc:
            if _worker_stopping():  # e.g. Chrome got the stop signal too: not a site failure
                logger.warning(
                    "Worker stopping: job handed back (%s) | site=%s keyword=%s", type(exc).__name__, task.site_name, task.keyword
                )
                raise _worker_shutdown_error() from None
            logger.exception(
                "Scrape unit failed | pipeline=%s site=%s keyword=%s",
                task.pipeline,
                task.site_name,
                task.keyword,
            )
            step_err = _build_step_error(
                run_id=task.run_id,
                pipeline=task.pipeline,
                site_name=task.site_name,
                keyword=task.keyword,
                step_name="scrape_execute",
                exc=exc,
                target_url=last_url_holder["url"],
            )
            raise ApplicationError(
                f"[{step_err.step_name}] {step_err.error_type}: {step_err.error_message}",
                dataclasses.asdict(step_err),
                type=step_err.error_type or "ScrapeExecutionError",
                non_retryable=_is_non_retryable(exc),
            ) from None
