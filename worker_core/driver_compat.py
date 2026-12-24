"""Selenium 4 driver factory, Selenium-3 locator shims, driver tracking, and heartbeats."""

from __future__ import annotations

import contextlib
import contextvars
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable

_CURRENT_DRIVER_STATE: contextvars.ContextVar[DriverExecutionState | None] = contextvars.ContextVar(
    "worker_driver_state", default=None
)

_LOCATOR_MAP = {
    "id": "id",
    "name": "name",
    "xpath": "xpath",
    "link_text": "link text",
    "partial_link_text": "partial link text",
    "tag_name": "tag name",
    "class_name": "class name",
    "css_selector": "css selector",
}


class DriverExecutionState:
    """Tracks drivers spawned during one scrape activity and the last visited URL."""

    def __init__(self, heartbeat_fn: Callable[[str], None] | None = None) -> None:
        self.heartbeat_fn = heartbeat_fn
        self.last_url: str | None = None
        self.drivers: list[Any] = []
        self.temp_dirs: list[str] = []

    def record_navigation(self, url: str) -> None:
        self.last_url = url
        if self.heartbeat_fn is not None:
            self.heartbeat_fn(f"nav:{url}")

    def pulse(self, label: str) -> None:
        if self.heartbeat_fn is not None:
            self.heartbeat_fn(label)

    def cleanup(self) -> None:
        quit_failed = False
        for drv in self.drivers:
            if not getattr(drv, "_worker_quit", False) and _chromedriver_gone(drv):
                drv._worker_quit = drv._worker_quit_failed = True  # quit() would only retry for ~15s
            if not getattr(drv, "_worker_quit", False):  # skip Chromes the scraper already closed
                with contextlib.suppress(Exception):
                    drv.quit()
            quit_failed = quit_failed or getattr(drv, "_worker_quit_failed", False)
        self.drivers.clear()
        if quit_failed:
            # chromedriver was gone (crashed or killed), so quit() could not reach Chrome.
            # Close the Chrome that uses this job's own temp profile; no other Chrome is touched.
            for tmp_dir in self.temp_dirs:
                with contextlib.suppress(Exception):
                    kill_chrome_using_profile(tmp_dir)
        for tmp_dir in self.temp_dirs:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        self.temp_dirs.clear()


def _chromedriver_gone(drv: Any) -> bool:
    """True when this driver's chromedriver process has already exited."""
    try:
        return drv.service.process.poll() is not None
    except Exception:
        return False  # unknown (e.g. a test double): just try quit()


def kill_chrome_using_profile(profile_dir: str) -> int:
    """Kill the processes whose command line names `profile_dir`; return how many were found.

    Only used for the job's own temp profile (auction_chrome_*), so it never closes a person's Chrome.
    """
    if "auction_chrome_" not in profile_dir:
        return 0  # safety: never sweep for a profile folder this worker did not create
    marker = profile_dir  # unique random folder name; Windows quotes it, Linux helpers rewrite argv
    me = {os.getpid(), os.getppid()}  # never this worker (or its launcher), whatever its command line
    if sys.platform == "win32":
        script = (
            "$m = $env:AUCTION_CHROME_PROFILE_ARG; $skip = $env:AUCTION_SKIP_PIDS -split ','; $n = 0; "
            "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'chrom' -and "
            "$_.CommandLine -and $_.CommandLine.Contains($m) -and ($skip -notcontains [string]$_.ProcessId) } | "
            "ForEach-Object { $n++; Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }; $n"
        )
        done = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            env={**os.environ, "AUCTION_CHROME_PROFILE_ARG": marker, "AUCTION_SKIP_PIDS": ",".join(map(str, me))},
            capture_output=True, text=True, timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return int(done.stdout.strip() or 0)
    found = 0
    for proc in Path("/proc").glob("[0-9]*"):
        if int(proc.name) in me:
            continue
        try:
            name = (proc / "comm").read_text(errors="replace")
            cmdline = (proc / "cmdline").read_bytes()
        except OSError:
            continue  # process ended or is not ours to read
        if "chrom" in name.lower() and marker.encode() in cmdline:
            found += 1
            with contextlib.suppress(OSError):
                os.kill(int(proc.name), signal.SIGKILL)
    return found


def get_driver_state() -> DriverExecutionState | None:
    """Return the active DriverExecutionState for the current task."""
    return _CURRENT_DRIVER_STATE.get()


@contextlib.contextmanager
def driver_execution_scope(
    heartbeat_fn: Callable[[str], None] | None = None,
    failure_capture: Callable[[DriverExecutionState], str | None] | None = None,
):
    """Context manager tracking all Chrome instances opened by a scraper and quitting them on exit.

    If the scraper fails (not a cancellation), `failure_capture` runs first, while Chrome is still
    open; the saved files' path is put on the exception as `_worker_evidence`.
    """
    state = DriverExecutionState(heartbeat_fn=heartbeat_fn)
    token = _CURRENT_DRIVER_STATE.set(state)
    try:
        yield state
    except Exception as exc:
        if failure_capture is not None and "Cancelled" not in type(exc).__name__:
            with contextlib.suppress(Exception):
                evidence = failure_capture(state)
                if evidence:
                    exc._worker_evidence = evidence  # type: ignore[attr-defined]
        raise
    finally:
        state.cleanup()
        _CURRENT_DRIVER_STATE.reset(token)


def attach_selenium3_finders(cls: type) -> None:
    """Attach Selenium 3 `find_element_by_*` / `find_elements_by_*` methods onto a class."""
    for suffix, by_val in _LOCATOR_MAP.items():
        single_name = f"find_element_by_{suffix}"
        multi_name = f"find_elements_by_{suffix}"

        if not hasattr(cls, single_name):
            def _make_single(by_const: str):
                def _find_single(self, value: str):
                    return self.find_element(by_const, value)
                return _find_single

            setattr(cls, single_name, _make_single(by_val))

        if not hasattr(cls, multi_name):
            def _make_multi(by_const: str):
                def _find_multi(self, value: str):
                    return self.find_elements(by_const, value)
                return _find_multi

            setattr(cls, multi_name, _make_multi(by_val))


def install_selenium_compat(
    headless: bool = False,
    chrome_binary_path: str | None = None,
    chromedriver_path: str | None = None,
) -> None:
    """Patch Selenium 4 `webdriver.Chrome`, `WebDriver`, and `WebElement` for legacy scrapers."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.remote.webdriver import WebDriver
    from selenium.webdriver.remote.webelement import WebElement

    attach_selenium3_finders(WebDriver)
    attach_selenium3_finders(WebElement)

    if getattr(WebDriver, "_worker_get_patched", False):
        return

    if hasattr(WebDriver, "get"):
        orig_get = WebDriver.get

        def _tracked_get(self, url: str) -> None:
            state = get_driver_state()
            if state is not None:
                state.record_navigation(url)
            return orig_get(self, url)

        WebDriver.get = _tracked_get  # type: ignore[method-assign]

    if hasattr(WebDriver, "quit"):
        orig_quit = WebDriver.quit

        def _tracked_quit(self) -> None:
            # Mark the driver as closed so cleanup does not quit it a second time
            # (a second quit retries against a dead chromedriver for ~12s).
            try:
                return orig_quit(self)
            except Exception:
                self._worker_quit_failed = True  # chromedriver gone: Chrome may still be running
                raise
            finally:
                self._worker_quit = True

        WebDriver.quit = _tracked_quit  # type: ignore[method-assign]
    WebDriver._worker_get_patched = True  # type: ignore[attr-defined]

    orig_chrome = webdriver.Chrome

    def _compat_chrome(*args: Any, **kwargs: Any):
        # Legacy scripts pass `executable_path=...` and sometimes `desired_capabilities=...`,
        # both removed in Selenium 4.10+. Strip them safely.
        kwargs.pop("executable_path", None)
        kwargs.pop("desired_capabilities", None)
        if args:
            args = ()

        options = kwargs.pop("options", None) or kwargs.pop("chrome_options", None) or Options()
        temp_profile = tempfile.mkdtemp(prefix="auction_chrome_")
        options.add_argument(f"--user-data-dir={temp_profile}")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        if headless:
            options.add_argument("--headless=new")
            options.add_argument("--window-size=1920,1080")  # headless default is 800x600: menus/buttons hide
        if chrome_binary_path and Path(chrome_binary_path).exists():
            options.binary_location = chrome_binary_path

        service = kwargs.pop("service", None)
        if service is None and chromedriver_path and os.path.isfile(chromedriver_path):
            service = Service(executable_path=chromedriver_path)

        driver = orig_chrome(service=service, options=options, **kwargs) if service else orig_chrome(
            options=options, **kwargs
        )
        state = get_driver_state()
        if state is not None:
            state.drivers.append(driver)
            state.temp_dirs.append(temp_profile)
        return driver

    webdriver.Chrome = _compat_chrome  # type: ignore[assignment]
