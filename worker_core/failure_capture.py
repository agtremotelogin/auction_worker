"""Save what the page looked like when a scraper script fails: a screenshot and the page HTML.

Works for every legacy script without changing it: the worker already tracks each job's Chrome
(`DriverExecutionState`), and the capture runs before that Chrome is closed. Files go to
`<failure dir>/<YYYY-MM-DD>/<HHMMSS>_<site>_<keyword>.png|.html` on the worker machine; the path is
added to the error message (so it shows in ErrorDetails and Temporal). Older days are deleted.
"""

from __future__ import annotations

import contextlib
import logging
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from worker_core.config import WorkerSettings
from worker_core.driver_compat import DriverExecutionState

logger = logging.getLogger(__name__)

# A frozen page must not block the job: give up on a screenshot/HTML after this long.
_CAPTURE_TIMEOUT_SEC = 20


def failure_dir(settings: WorkerSettings) -> Path:
    log_dir = settings.worker_log_dir or settings.worker_root_dir / "logs"
    return settings.failure_capture_dir or log_dir / "failures"


def make_failure_capture(
    settings: WorkerSettings,
    site_name: str,
    keyword: str | None,
) -> Callable[[DriverExecutionState], str | None] | None:
    """Return a capture function for one job, or None when capturing is off (FAILURE_CAPTURE_DAYS=0)."""
    keep_days = settings.failure_capture_days
    if keep_days <= 0:
        return None
    base = failure_dir(settings)

    def capture(state: DriverExecutionState) -> str | None:
        open_drivers = [d for d in state.drivers if not getattr(d, "_worker_quit", False)]
        if not open_drivers:
            return None  # the script closed Chrome itself before failing: nothing to capture
        driver = open_drivers[-1]  # the newest Chrome is the one the script was using
        now = datetime.now()
        day_dir = base / now.strftime("%Y-%m-%d")
        day_dir.mkdir(parents=True, exist_ok=True)
        stem = day_dir / _safe_name(f"{now:%H%M%S}_{site_name}_{keyword or 'alldata'}")

        png_ok = bool(_with_timeout(lambda: driver.save_screenshot(f"{stem}.png")))
        html = _with_timeout(lambda: driver.page_source)
        if html:
            Path(f"{stem}.html").write_text(str(html), encoding="utf-8", errors="replace")
        _delete_old_days(base, keep_days, today=now)
        if not png_ok and not html:
            return None
        logger.warning("Saved failure page | site=%s keyword=%s files=%s.png/.html", site_name, keyword or "-", stem)
        return str(stem)

    return capture


def _safe_name(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:120]


def _with_timeout(fn: Callable[[], Any]) -> Any:
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        return pool.submit(fn).result(timeout=_CAPTURE_TIMEOUT_SEC)
    except (FutureTimeout, Exception):  # noqa: BLE001 - capturing is best effort
        return None
    finally:
        pool.shutdown(wait=False)


def _delete_old_days(base: Path, keep_days: int, today: datetime) -> None:
    oldest_kept = (today - timedelta(days=keep_days - 1)).strftime("%Y-%m-%d")
    with contextlib.suppress(OSError):
        for day_dir in base.iterdir():
            if day_dir.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", day_dir.name) and day_dir.name < oldest_kept:
                shutil.rmtree(day_dir, ignore_errors=True)
