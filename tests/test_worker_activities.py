"""Tests for Chunk 6: WorkerActivities strict pipeline isolation & step error capture."""

from __future__ import annotations

import sys
from pathlib import Path
from types import ModuleType

import pytest


def _install_fake_temporalio_if_missing() -> None:
    """Provide minimal temporalio stubs when running unit tests without temporalio wheel."""
    if "temporalio" in sys.modules:
        return
    try:
        import temporalio  # noqa: F401
        return
    except ImportError:
        pass

    t_mod = ModuleType("temporalio")
    act_mod = ModuleType("temporalio.activity")
    exc_mod = ModuleType("temporalio.exceptions")
    wrk_mod = ModuleType("temporalio.worker")
    cli_mod = ModuleType("temporalio.client")

    def defn(name: str | None = None):
        def _wrap(fn):
            fn._activity_name = name or fn.__name__
            return fn
        return _wrap

    act_mod.defn = defn
    act_mod.in_activity = lambda: False
    act_mod.is_cancelled = lambda: False
    act_mod.heartbeat = lambda *_a, **_kw: None

    class ApplicationError(Exception):
        def __init__(self, message: str, *details, type: str | None = None, non_retryable: bool = False):
            super().__init__(message)
            self.details = list(details)
            self.type = type
            self.non_retryable = non_retryable

    class CancelledError(Exception):
        pass

    exc_mod.ApplicationError = ApplicationError
    exc_mod.CancelledError = CancelledError

    class _Dummy:
        def __init__(self, *a, **kw):
            pass

    wrk_mod.Worker = _Dummy
    cli_mod.Client = _Dummy
    cli_mod.TLSConfig = _Dummy

    t_mod.activity = act_mod
    t_mod.exceptions = exc_mod
    t_mod.worker = wrk_mod
    t_mod.client = cli_mod

    sys.modules["temporalio"] = t_mod
    sys.modules["temporalio.activity"] = act_mod
    sys.modules["temporalio.exceptions"] = exc_mod
    sys.modules["temporalio.worker"] = wrk_mod
    sys.modules["temporalio.client"] = cli_mod


_install_fake_temporalio_if_missing()

from temporalio.exceptions import ApplicationError, CancelledError  # noqa: E402
from worker_core import activities as activities_mod  # noqa: E402
from worker_core.activities import WorkerActivities  # noqa: E402
from worker_core.config import WorkerSettings  # noqa: E402
from worker_core.contracts import (  # noqa: E402
    CONTRACT_VERSION,
    ScrapeUnitTask,
    SubLinkDiscoveryTask,
)


def test_strict_pipeline_and_folder_rejection():
    settings = WorkerSettings(_env_file=None)
    alldata_worker = WorkerActivities(allowed_pipeline="alldata", settings=settings)

    mismatched_task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id="r1",
        pipeline="keyword",
        site_id=1,
        site_name="allsurplus",
        site_category=None,
        script_folder="Scripts",
        script_name="allsurplus.py",
        keyword="Pipe",
    )
    with pytest.raises(ApplicationError) as exc_info:
        alldata_worker.execute_scrape_unit(mismatched_task)
    assert exc_info.value.non_retryable is True
    assert exc_info.value.type == "PipelineMismatchError"

    bad_folder_task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id="r2",
        pipeline="alldata",
        site_id=1,
        site_name="allsurplus",
        site_category=None,
        script_folder="Scripts",  # wrong folder for alldata!
        script_name="allsurplus.py",
    )
    with pytest.raises(ApplicationError) as exc_info2:
        alldata_worker.execute_scrape_unit(bad_folder_task)
    assert exc_info2.value.non_retryable is True
    assert exc_info2.value.type == "ScriptFolderMismatchError"

    bad_contract_sub = SubLinkDiscoveryTask(
        contract_version="0.1",
        run_id="r3",
        pipeline="alldata",
        site_id=1,
        site_name="crgllc",
        sub_script_name="crgllcLinkURL.py",
    )
    with pytest.raises(ApplicationError) as exc_info3:
        alldata_worker.discover_sub_links(bad_contract_sub)
    assert exc_info3.value.non_retryable is True
    assert exc_info3.value.type == "ContractMismatchError"


def test_step_error_capture_retryable_vs_non_retryable(tmp_path: Path):
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "broken_transient.py").write_text(
        """
def broken_transient(keyword, site_link_url, a, b):
    raise RuntimeError("Transient network timeout")
""",
        encoding="utf-8",
    )

    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    kw_worker = WorkerActivities(allowed_pipeline="keyword", settings=settings)

    transient_task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id="run-err-1",
        pipeline="keyword",
        site_id=2,
        site_name="broken_transient",
        site_category=None,
        script_folder="Scripts",
        script_name="broken_transient.py",
        keyword="Pipe",
        site_link_url="https://example.com/start",
    )
    with pytest.raises(ApplicationError) as exc1:
        kw_worker.execute_scrape_unit(transient_task)
    assert exc1.value.non_retryable is False
    detail = exc1.value.details[0]
    assert detail["step_name"] == "scrape_execute"
    assert detail["error_type"] == "RuntimeError"
    assert detail["target_url"] == "https://example.com/start"
    assert "Transient network timeout" in detail["traceback"]

    missing_task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id="run-err-2",
        pipeline="keyword",
        site_id=3,
        site_name="machinio",
        site_category=None,
        script_folder="Scripts",
        script_name="machinio.py",
        keyword="Lathe",
    )
    with pytest.raises(ApplicationError) as exc2:
        kw_worker.execute_scrape_unit(missing_task)
    assert exc2.value.non_retryable is True  # ModuleNotFoundError should not waste retries


def test_discover_sub_links_success(tmp_path: Path):
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "demoLinkURL.py").write_text(
        """
def demoLinkURL(urls):
    return ['https://site.com/auc/1', 'https://site.com/auc/2']
""",
        encoding="utf-8",
    )
    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    kw_worker = WorkerActivities(allowed_pipeline="keyword", settings=settings)

    res = kw_worker.discover_sub_links(
        SubLinkDiscoveryTask(
            contract_version=CONTRACT_VERSION,
            run_id="run-sub",
            pipeline="keyword",
            site_id=8,
            site_name="demo",
            sub_script_name="demoLinkURL.py",
        )
    )
    assert res.urls == ["https://site.com/auc/1", "https://site.com/auc/2"]


def test_worker_activity_cancellation_stops_scraper_and_closes_driver(tmp_path: Path, monkeypatch):
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "cancel_site.py").write_text(
        """
from filterScripts import uniqueLotNo

def cancel_site(keyword, site_link_url, a, b):
    uniqueLotNo("https://example.com/lot/1")
    raise AssertionError("Scraper should have aborted on cancellation")
""",
        encoding="utf-8",
    )

    state = {"cancelled": False, "quit_called": False}

    class FakeDriver:
        def quit(self):
            state["quit_called"] = True

    monkeypatch.setattr(activities_mod.activity, "in_activity", lambda: True)
    monkeypatch.setattr(activities_mod.activity, "is_cancelled", lambda: state["cancelled"])

    def _heartbeat(_detail):
        st = activities_mod.get_driver_state()
        if st is not None and not st.drivers:
            st.drivers.append(FakeDriver())
        state["cancelled"] = True

    monkeypatch.setattr(activities_mod.activity, "heartbeat", _heartbeat)

    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    kw_worker = WorkerActivities(allowed_pipeline="keyword", settings=settings)

    task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id="run-cancel-1",
        pipeline="keyword",
        site_id=9,
        site_name="cancel_site",
        site_category=None,
        script_folder="Scripts",
        script_name="cancel_site.py",
        keyword="Lathe",
    )
    with pytest.raises(CancelledError):
        kw_worker.execute_scrape_unit(task)
    assert state["quit_called"] is True

    # discover_sub_links also propagates CancelledError immediately when cancelled
    sub_task = SubLinkDiscoveryTask(
        contract_version=CONTRACT_VERSION,
        run_id="run-cancel-sub",
        pipeline="keyword",
        site_id=9,
        site_name="cancel_site",
        sub_script_name="cancel_site.py",
    )
    with pytest.raises(CancelledError):
        kw_worker.discover_sub_links(sub_task)


def test_job_cancelled_by_worker_stop_is_handed_back_as_retryable(tmp_path: Path, monkeypatch):
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "stop_site.py").write_text(
        """
from filterScripts import uniqueLotNo

def stop_site(keyword, site_link_url, a, b):
    uniqueLotNo("https://example.com/lot/1")
    raise AssertionError("Scraper should have aborted when the worker stopped")
""",
        encoding="utf-8",
    )
    state = {"cancelled": False, "quit_called": False}

    class FakeDriver:
        def quit(self):
            state["quit_called"] = True

    def _heartbeat(_detail):
        st = activities_mod.get_driver_state()
        if st is not None and not st.drivers:
            st.drivers.append(FakeDriver())
        state["cancelled"] = True  # the worker is stopping: Temporal cancels the running job

    monkeypatch.setattr(activities_mod.activity, "in_activity", lambda: True)
    monkeypatch.setattr(activities_mod.activity, "is_cancelled", lambda: state["cancelled"])
    monkeypatch.setattr(activities_mod.activity, "is_worker_shutdown", lambda: True)
    monkeypatch.setattr(activities_mod.activity, "heartbeat", _heartbeat)

    kw_worker = WorkerActivities(allowed_pipeline="keyword", settings=WorkerSettings(_env_file=None, worker_root_dir=tmp_path))
    task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION, run_id="run-stop-1", pipeline="keyword", site_id=9, site_name="stop_site",
        site_category=None, script_folder="Scripts", script_name="stop_site.py", keyword="Lathe",
    )
    with pytest.raises(ApplicationError) as err:
        kw_worker.execute_scrape_unit(task)
    assert err.value.type == "WorkerShutdown" and not err.value.non_retryable  # Temporal runs it again soon
    assert state["quit_called"] is True  # Chrome closed

    # Any other error while the worker is stopping (e.g. Chrome got the stop signal too) is not a
    # site failure: the job is handed back the same way.
    (scripts / "dead_chrome.py").write_text(
        "def dead_chrome(keyword, site_link_url, a, b):\n    raise RuntimeError('chrome not reachable')\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(activities_mod.activity, "is_cancelled", lambda: False)
    dead = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION, run_id="run-stop-2", pipeline="keyword", site_id=9, site_name="dead_chrome",
        site_category=None, script_folder="Scripts", script_name="dead_chrome.py", keyword="Lathe",
    )
    with pytest.raises(ApplicationError) as err2:
        kw_worker.execute_scrape_unit(dead)
    assert err2.value.type == "WorkerShutdown" and not err2.value.non_retryable


def test_stop_signal_shuts_the_worker_down_politely(monkeypatch):
    import asyncio
    import signal

    from worker_core import runner

    handlers = {}
    monkeypatch.setattr(runner.signal, "signal", lambda sig, h: handlers.__setitem__(sig, h))

    class FakeWorker:
        def __init__(self):
            self.stopped = asyncio.Event()
            self.shutdown_called = False

        async def run(self):
            await self.stopped.wait()

        async def shutdown(self):
            self.shutdown_called = True
            self.stopped.set()

    async def scenario():
        w = FakeWorker()
        task = asyncio.create_task(runner.run_until_stopped(w, grace_sec=10))
        await asyncio.sleep(0)
        handlers[signal.SIGTERM](signal.SIGTERM)  # systemd stop
        await asyncio.wait_for(task, timeout=5)
        return w

    w = asyncio.run(scenario())
    assert w.shutdown_called
    assert handlers[signal.SIGTERM] is signal.SIG_DFL  # a second stop signal kills at once


def test_step_error_payload_is_bounded_for_temporal_size_limit(tmp_path: Path):
    scripts = tmp_path / "Scripts"
    scripts.mkdir()
    (scripts / "huge_selenium_err.py").write_text(
        """
def huge_selenium_err(keyword, site_link_url, a, b):
    noisy = "Message: element not interactable\\nStacktrace:\\nSymbols not available.\\n" + ("\\t(No symbol) [0x1234]\\n" * 40)
    raise RuntimeError(noisy)
""",
        encoding="utf-8",
    )
    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    kw_worker = WorkerActivities(allowed_pipeline="keyword", settings=settings)
    task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id="run-size-1",
        pipeline="keyword",
        site_id=3,
        site_name="allsurplus",
        site_category=None,
        script_folder="Scripts",
        script_name="huge_selenium_err.py",
        keyword="Lathe",
    )
    with pytest.raises(ApplicationError) as exc_info:
        kw_worker.execute_scrape_unit(task)
    assert exc_info.value.__cause__ is None
    assert "Stacktrace:" not in str(exc_info.value)
    assert "Symbols not available" not in str(exc_info.value)
    detail = exc_info.value.details[0]
    assert len(detail["traceback"]) <= 900
    assert "huge_selenium_err.py" in detail["traceback"]


# --- Failure capture: screenshot + page HTML when a script fails (no script changes needed) ---

_CAPTURE_SCRIPT = """
from worker_core.driver_compat import get_driver_state

class FakeChrome:
    page_source = "<html><body>Access denied</body></html>"
    def __init__(self, log):
        self.log = log
    def save_screenshot(self, path):
        open(path, "wb").write(b"PNG")
        self.log.append("screenshot")
        return True
    def quit(self):
        self.log.append("quit")
        self._worker_quit = True

LOG = []

def {name}(keyword, site_link_url, a, b):
    drv = FakeChrome(LOG)
    get_driver_state().drivers.append(drv)   # what webdriver.Chrome(...) does via the shim
    {before_fail}
    raise RuntimeError("no such element: #search")
"""


def _capture_task(script: str) -> ScrapeUnitTask:
    return ScrapeUnitTask(
        contract_version=CONTRACT_VERSION, run_id="run-cap", pipeline="keyword", site_id=4,
        site_name="bid2buy", site_category=None, script_folder="Scripts", script_name=f"{script}.py",
        keyword="Pipe Fittings",
    )


def test_failed_script_page_is_saved_before_chrome_closes(tmp_path: Path):
    import sys as _sys

    (tmp_path / "Scripts").mkdir()
    (tmp_path / "Scripts" / "capture_site.py").write_text(
        _CAPTURE_SCRIPT.format(name="capture_site", before_fail="pass"), encoding="utf-8")
    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path, failure_capture_dir=tmp_path / "failures")
    old_day = tmp_path / "failures" / "2000-01-01"
    old_day.mkdir(parents=True)

    with pytest.raises(ApplicationError) as exc_info:
        WorkerActivities(allowed_pipeline="keyword", settings=settings).execute_scrape_unit(_capture_task("capture_site"))

    saved = sorted(p.name for p in (tmp_path / "failures").rglob("*.*"))
    assert len(saved) == 2 and saved[0].endswith("_bid2buy_Pipe_Fittings.html") and saved[1].endswith(".png")
    html = next((tmp_path / "failures").rglob("*.html")).read_text(encoding="utf-8")
    assert "Access denied" in html
    assert not old_day.exists()  # days older than FAILURE_CAPTURE_DAYS are deleted
    assert " | page saved on " in str(exc_info.value) and ".png/.html" in str(exc_info.value)
    mod = next(m for name, m in list(_sys.modules.items()) if name.endswith("capture_site") and hasattr(m, "LOG"))
    assert mod.LOG == ["screenshot", "quit"]  # captured first, then Chrome closed


def test_no_capture_when_script_closed_chrome_or_capture_is_off(tmp_path: Path):
    (tmp_path / "Scripts").mkdir()
    (tmp_path / "Scripts" / "closes_first.py").write_text(
        _CAPTURE_SCRIPT.format(name="closes_first", before_fail="drv.quit()"), encoding="utf-8")
    (tmp_path / "Scripts" / "capture_off.py").write_text(
        _CAPTURE_SCRIPT.format(name="capture_off", before_fail="pass"), encoding="utf-8")

    on = WorkerSettings(_env_file=None, worker_root_dir=tmp_path, failure_capture_dir=tmp_path / "f1")
    with pytest.raises(ApplicationError) as e1:
        WorkerActivities(allowed_pipeline="keyword", settings=on).execute_scrape_unit(_capture_task("closes_first"))
    off = WorkerSettings(_env_file=None, worker_root_dir=tmp_path, failure_capture_dir=tmp_path / "f2",
                         failure_capture_days=0)
    with pytest.raises(ApplicationError) as e2:
        WorkerActivities(allowed_pipeline="keyword", settings=off).execute_scrape_unit(_capture_task("capture_off"))

    for e, d in ((e1, "f1"), (e2, "f2")):
        assert "page saved" not in str(e.value)
        assert not list((tmp_path / d).rglob("*.*")) if (tmp_path / d).exists() else True
