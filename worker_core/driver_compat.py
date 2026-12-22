"""Selenium 4 driver factory, Selenium-3 locator shims, driver tracking, and heartbeats."""

from __future__ import annotations

import contextlib
import contextvars
import os
import shutil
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
        for drv in self.drivers:
            if getattr(drv, "_worker_quit", False):
                continue  # the scraper already closed this Chrome itself
            with contextlib.suppress(Exception):
                drv.quit()
        self.drivers.clear()
        for tmp_dir in self.temp_dirs:
            shutil.rmtree(tmp_dir, ignore_errors=True)
        self.temp_dirs.clear()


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
