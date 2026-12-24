"""Tests for Chunk 5: driver_compat, worker_filters, scraper_adapter, and all 264 scrapers."""

from __future__ import annotations

import gzip
import json
import py_compile
import sys
from pathlib import Path
from types import ModuleType

import httpx
import pandas as pd

from worker_core import worker_filters
from worker_core.config import WorkerSettings
from worker_core.contracts import FilterRuleSet, ScrapeUnitTask
from worker_core.driver_compat import attach_selenium3_finders, driver_execution_scope
from worker_core.ingest_client import IngestClient
from worker_core.scraper_adapter import (
    execute_scrape_unit_with_adapter,
    install_runtime_shims,
    load_scraper_callable,
)


def _install_fake_selenium_if_missing() -> None:
    """Allow offline import testing of all 264 scrapers even if selenium isn't installed in CI."""
    if "selenium" in sys.modules:
        return
    try:
        import selenium  # noqa: F401
        return
    except ImportError:
        pass

    class _Dummy:
        def __init__(self, *args, **kwargs):
            pass

        def get(self, _url: str) -> None:
            pass

        def __getattr__(self, _name):
            return _Dummy()

    def _make_mod(name: str) -> ModuleType:
        mod = ModuleType(name)
        sys.modules[name] = mod
        return mod

    sel = _make_mod("selenium")
    wd = _make_mod("selenium.webdriver")
    wd.Chrome = _Dummy
    sel.webdriver = wd
    for sub in (
        "selenium.common",
        "selenium.common.exceptions",
        "selenium.webdriver.chrome",
        "selenium.webdriver.chrome.options",
        "selenium.webdriver.chrome.service",
        "selenium.webdriver.common",
        "selenium.webdriver.common.action_chains",
        "selenium.webdriver.common.by",
        "selenium.webdriver.common.desired_capabilities",
        "selenium.webdriver.common.keys",
        "selenium.webdriver.remote",
        "selenium.webdriver.remote.webdriver",
        "selenium.webdriver.remote.webelement",
        "selenium.webdriver.support",
        "selenium.webdriver.support.expected_conditions",
        "selenium.webdriver.support.ui",
    ):
        m = _make_mod(sub)
        for attr in (
            "Options",
            "Service",
            "ActionChains",
            "By",
            "DesiredCapabilities",
            "Keys",
            "Select",
            "WebDriverWait",
            "TimeoutException",
            "WebDriver",
            "WebElement",
        ):
            setattr(m, attr, _Dummy)


def test_attach_selenium3_finders_and_driver_scope():
    class FakeDriver:
        def __init__(self):
            self.calls = []
            self.quit_called = False

        def find_element(self, by, val):
            self.calls.append(("one", by, val))
            return f"{by}:{val}"

        def find_elements(self, by, val):
            self.calls.append(("many", by, val))
            return [f"{by}:{val}"]

        def quit(self):
            self.quit_called = True

    attach_selenium3_finders(FakeDriver)
    drv = FakeDriver()
    assert drv.find_element_by_id("q") == "id:q"
    assert drv.find_element_by_css_selector("div.a") == "css selector:div.a"
    assert drv.find_elements_by_xpath("//a") == ["xpath://a"]

    heartbeats = []
    with driver_execution_scope(heartbeat_fn=heartbeats.append) as state:
        state.drivers.append(drv)
        state.record_navigation("https://example.com/lot/1")
        assert state.last_url == "https://example.com/lot/1"

    assert drv.quit_called is True
    assert heartbeats == ["nav:https://example.com/lot/1"]


def test_worker_filters_and_unique_lot_no_via_http():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        return httpx.Response(200, json={"existing": {u: ("/seen" in u) for u in body["urls"]}})

    http_client = httpx.Client(base_url="http://master.local:8000", transport=httpx.MockTransport(handler))
    with IngestClient("http://master.local:8000", client=http_client) as ingest_client:
        with worker_filters.filter_runtime_scope(url_checker=ingest_client):
            assert worker_filters.uniqueLotNo("https://site.com/seen") == "Available"
            assert worker_filters.uniqueLotNo("https://site.com/fresh") == "https://site.com/fresh"

    assert worker_filters.saveImageInFolder("http://img", "site", "1") == "Not available"
    assert worker_filters.removeSpecialChars("Steel Pipe - 10'!") == "Steel Pipe  10"

    df = pd.DataFrame(
        [
            {"Item_Name": "Steel Pipe", "Description": "Carbon steel"},
            {"Item_Name": "PVC Pipe", "Description": "Plastic"},
            {"Item_Name": "Copper Wire", "Description": "Electrical"},
        ]
    )
    rules = {"pipe": (["pvc", "plastic"], ["steel"])}
    filtered = worker_filters.filterdataframe(df, ["Item_Name"], "Pipe", rules)
    assert len(filtered) == 1
    assert filtered.iloc[0]["Item_Name"] == "Steel Pipe"

    # Missing keyword in rules should not raise NameError (legacy bug fix)
    passthru = worker_filters.filterdataPosiNegiword(df, ["Item_Name", "Description"], "Unknown", rules)
    assert len(passthru) == 3

    mand_filtered = worker_filters.filterdataPosiMandtryword(df, ["Item_Name", "Description"], "Plate", {"plate": ["steel"]})
    assert len(mand_filtered) == 1


def test_all_264_scrapers_compile_and_resolve_under_shims():
    _install_fake_selenium_if_missing()
    settings = WorkerSettings(_env_file=None)
    install_runtime_shims(settings, install_selenium=False)

    root = settings.worker_root_dir
    total_checked = 0
    for folder_name in ("Scripts", "AllDataScript"):
        folder = root / folder_name
        py_files = sorted(folder.glob("*.py"))
        assert len(py_files) > 0
        for py_file in py_files:
            py_compile.compile(str(py_file), doraise=True)
            _mod, fn = load_scraper_callable(folder, py_file.name)
            assert callable(fn)
            total_checked += 1

    assert total_checked == 264


def test_execute_scrape_unit_with_adapter_end_to_end(tmp_path: Path):
    scripts_dir = tmp_path / "Scripts"
    scripts_dir.mkdir(parents=True)
    (scripts_dir / "demo_site.py").write_text(
        """
import configparser
import pandas as pd
from filterScripts import removeSpecialChars, saveImageInFolder

config = configparser.RawConfigParser()
config.read('../conf/expert.properties')
_raw = config.get('GlobalConfig', 'expert.global.datafloder.raw.path')

def demo_site(keyword, SiteName, negitivePostiveKeyword, lengthOfDataFrame, FinalInsertedCount, FinalInsertedCountDF):
    img = saveImageInFolder('https://img/1.jpg', SiteName, '10')
    df = pd.DataFrame([
        {
            'Lot_No': '10',
            'Item_Name': removeSpecialChars('Steel Pipe!'),
            'Description': 'Seamless carbon steel',
            'Location': 'Houston TX',
            'Auction_Type': 'Online',
            'AuctionDate': '12/30/2026',
            'Auctioneer': 'Demo',
            'URL': 'https://demo/10',
            'Img_URL': 'https://img/1.jpg',
            'imageName': img,
        },
        {
            'Lot_No': '11',
            'Item_Name': 'PVC Pipe',
            'Description': 'Plastic',
            'Location': 'Houston TX',
            'Auction_Type': 'Online',
            'AuctionDate': '12/30/2026',
            'Auctioneer': 'Demo',
            'URL': 'https://demo/11',
            'Img_URL': 'https://img/2.jpg',
            'imageName': img,
        },
    ])
    return [2, 2, df]
""",
        encoding="utf-8",
    )

    uploaded = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        uploaded.append(body)
        return httpx.Response(
            200,
            json={
                "run_id": body["run_id"],
                "batch_seq": body["batch_seq"],
                "received_count": len(body["lots"]),
                "upserted_count": len(body["lots"]),
            },
        )

    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    task = ScrapeUnitTask(
        contract_version="1.0",
        run_id="run-demo",
        pipeline="keyword",  # post-scrape filters apply to the keyword pipeline only
        site_id=42,
        site_name="demo_site",
        site_category=None,
        script_folder="Scripts",
        script_name="demo_site.py",
        keyword="Pipe",
        filter_rules=FilterRuleSet(negative_positive={"pipe": (["pvc"], ["steel"])}),
    )

    http_client = httpx.Client(base_url="http://master.local:8000", transport=httpx.MockTransport(handler))
    with IngestClient("http://master.local:8000", client=http_client) as ingest_client:
        stats = execute_scrape_unit_with_adapter(task, settings, ingest_client)

    assert stats.raw_count == 2
    assert stats.filtered_count == 1  # PVC filtered out by post-scrape filter
    assert stats.inserted_count == 1
    assert stats.batches_sent == 1
    assert uploaded[0]["lots"][0]["item_name"] == "Steel Pipe"


def test_legacy_parity_post_scrape_filters():
    from worker_core.scraper_adapter import apply_post_scrape_filters

    df = pd.DataFrame({"Item_Name": ["lathe machine", "office chair"], "Description": ["metal", "wood"]})
    cols = ["Item_Name", "Description"]

    # Empty Pos list -> no positive filter, keep all rows (legacy behaviour)
    assert len(worker_filters.filterdataPosiNegiword(df, cols, "lathe", {"lathe": ([], [])})) == 2
    assert len(worker_filters.filterdataPosiNegiword(df, cols, "lathe", {"lathe": ([], ["", " "])})) == 2
    # Real positive words still filter
    assert len(worker_filters.filterdataPosiNegiword(df, cols, "lathe", {"lathe": ([], ["lathe"])})) == 1
    # Empty mandatory list -> keep all rows
    assert len(worker_filters.filterdataPosiMandtryword(df, cols, "plate", {"plate": []})) == 2

    rules = FilterRuleSet(negative_positive={"lathe": ([], ["lathe"])})

    def task(pipeline: str) -> ScrapeUnitTask:
        return ScrapeUnitTask(
            contract_version="1.0",
            run_id="r",
            pipeline=pipeline,
            site_id=1,
            site_name="s",
            site_category=None,
            script_folder="Scripts",
            script_name="s.py",
            keyword="lathe",
            filter_rules=rules,
        )

    # Keyword pipeline is post-filtered; cloud is not (legacy CloudMaster saved raw results)
    assert len(apply_post_scrape_filters(df, task("keyword"))) == 1
    assert len(apply_post_scrape_filters(df, task("cloud"))) == 2


def test_cleanup_skips_drivers_the_scraper_already_quit():
    from worker_core.driver_compat import DriverExecutionState

    class FakeDriver:
        def __init__(self, already_quit: bool) -> None:
            self.quit_calls = 0
            if already_quit:
                self._worker_quit = True

        def quit(self) -> None:
            self.quit_calls += 1

    state = DriverExecutionState()
    closed_by_scraper, still_open = FakeDriver(True), FakeDriver(False)
    state.drivers.extend([closed_by_scraper, still_open])
    state.cleanup()

    assert closed_by_scraper.quit_calls == 0  # no second quit -> no retry noise
    assert still_open.quit_calls == 1  # Chromes the scraper left open are still closed


def test_patched_quit_marks_driver_even_if_quit_fails():
    import contextlib

    from selenium.webdriver.remote.webdriver import WebDriver

    install_runtime_shims(WorkerSettings(_env_file=None))
    drv = object.__new__(WebDriver)  # bare instance: the real quit() raises
    with contextlib.suppress(Exception):
        drv.quit()
    assert getattr(drv, "_worker_quit", False) is True


def test_cleanup_closes_chrome_left_behind_when_chromedriver_died(monkeypatch, tmp_path):
    from worker_core import driver_compat
    from worker_core.driver_compat import DriverExecutionState

    swept: list[str] = []
    monkeypatch.setattr(driver_compat, "kill_chrome_using_profile", lambda d: swept.append(d) or 8)

    class DeadService:
        class process:  # noqa: N801 - mimics subprocess.Popen
            @staticmethod
            def poll():
                return 1  # chromedriver already exited

    class Driver:
        def __init__(self, service=None) -> None:
            self.quit_calls = 0
            if service:
                self.service = service

        def quit(self) -> None:
            self.quit_calls += 1

    healthy_profile = tmp_path / "auction_chrome_ok"
    orphan_profile = tmp_path / "auction_chrome_orphan"

    state = DriverExecutionState()
    healthy = Driver()
    state.drivers.append(healthy)
    state.temp_dirs.append(str(healthy_profile))
    state.cleanup()
    assert healthy.quit_calls == 1 and swept == []  # normal case: plain quit, no process sweep

    state = DriverExecutionState()
    orphaned = Driver(DeadService())
    state.drivers.append(orphaned)
    state.temp_dirs.append(str(orphan_profile))
    state.cleanup()
    assert orphaned.quit_calls == 0  # no ~15s of retries against a dead chromedriver
    assert swept == [str(orphan_profile)]  # Chrome with this job's profile is closed instead


def test_chrome_sweep_only_touches_the_workers_own_temp_profiles(monkeypatch):
    import subprocess

    from worker_core.driver_compat import kill_chrome_using_profile

    calls: list = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: calls.append((a, k)))
    assert kill_chrome_using_profile(r"C:\Users\me\AppData\Local\Google\Chrome\User Data") == 0
    assert calls == []  # a normal Chrome profile is never swept


def test_each_worker_on_a_vm_gets_its_own_log_file(tmp_path):
    from worker_core import worker_logging as wl

    wl._CLAIMED_SLOTS.clear()
    first = wl.claim_log_slot(tmp_path, "keyword")
    assert wl.claim_log_slot(tmp_path, "keyword") == first == 1  # same worker again: same file

    held_by_worker_1 = wl._CLAIMED_SLOTS.pop(f"{tmp_path.resolve()}|keyword")  # pretend it's another process
    assert wl.claim_log_slot(tmp_path, "keyword") == 2  # a second worker running -> file -2
    assert wl.claim_log_slot(tmp_path, "alldata") == 1  # other pipelines count on their own

    wl._CLAIMED_SLOTS.clear()
    held_by_worker_1[1].close()  # worker 1 stopped -> its number is free again
    assert wl.claim_log_slot(tmp_path, "keyword") == 1
    for _, lock_file in wl._CLAIMED_SLOTS.values():
        lock_file.close()
    wl._CLAIMED_SLOTS.clear()
