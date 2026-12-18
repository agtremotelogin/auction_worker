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
