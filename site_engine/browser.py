"""The only place that talks to Selenium.

Everything the engine needs from a browser is a method here (open, wait, read, click, type...),
so the engine and paging code stay readable and can be tested with a fake browser.
Waits are explicit (poll until something appears), never long fixed sleeps.
"""

from __future__ import annotations

import logging
import re
import time
from typing import Any, Callable

from site_engine.errors import SiteBlockedError, SiteDownError, SiteLayoutError, is_stop_request
from site_engine.locator import Locator

log = logging.getLogger("site_engine")

# Pages that mean "the site refused us", not "the page changed".
_BLOCK_TITLES = ("just a moment", "attention required", "access denied", "request blocked",
                 "the request could not be satisfied", "403 forbidden", "security check",
                 "confirm you are human")
_BLOCK_TEXTS = ("verify you are human", "confirm you are human", "performing security verification", "request blocked",
                "the request is blocked",
                "the request could not be satisfied", "checking your browser", "access denied")
# Server error pages: the site is down or broken, not changed and not blocking us.
# "example.com | 526: Invalid SSL certificate" (Cloudflare 52x), "502 Bad Gateway", "503 Service Unavailable".
_DOWN_TITLE = re.compile(
    r"\|\s*5\d\d:|bad gateway|service (temporarily )?unavailable|gateway time-?out"
    r"|web server is down|internal server error",
    re.IGNORECASE,
)
_POLL = 0.4
# Stop waiting for a page to finish loading after this long and use what has loaded so far.
# Must stay well under Selenium's own 120 s call timeout: past that, Selenium gives up with a
# ReadTimeoutError (and retries the stuck call), costing up to 5 minutes for one page.
PAGE_LOAD_LIMIT_SEC = 60


class SeleniumBrowser:
    """Thin wrapper around a Selenium WebDriver."""

    def __init__(self, driver: Any) -> None:
        self.driver = driver
        try:
            driver.set_page_load_timeout(PAGE_LOAD_LIMIT_SEC)
        except Exception as _exc:  # noqa: BLE001 - a test double may not support it
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
        # Like the legacy scripts: some sites change layout when small. Headless Chrome "maximizes"
        # to 800x600, so keep the starting size (1920x1080 from the driver factory) if it was bigger.
        try:
            before = driver.get_window_size()
            driver.maximize_window()
            after = driver.get_window_size()
            if after["width"] < before["width"] or after["height"] < before["height"]:
                driver.set_window_size(before["width"], before["height"])
        except Exception as _exc:  # noqa: BLE001 - not supported in every mode
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            pass

    # ---- navigation -------------------------------------------------------------------------
    def open(self, url: str) -> None:
        from selenium.common.exceptions import TimeoutException

        try:
            self.driver.get(url)
        except TimeoutException:
            # Some sites never finish loading (a stuck ad, tracker or chat widget) although the
            # lots are already on the page. Stop the loading and carry on: the normal waits for
            # lot cards / "no results" then decide whether the page is usable.
            log.warning("page still loading after %ss, using what has loaded: %s", PAGE_LOAD_LIMIT_SEC, url)
            _safe(lambda: self.driver.execute_script("window.stop();"))
        self.raise_if_blocked(title_only=True)

    @property
    def current_url(self) -> str:
        try:
            return str(self.driver.current_url)
        except Exception as _exc:  # noqa: BLE001 - a dead browser must not hide the real error
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            return ""

    def pause(self, seconds: float) -> None:
        if seconds > 0:
            time.sleep(seconds)

    def quit(self) -> None:
        try:
            self.driver.quit()
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            pass

    # ---- finding and reading ----------------------------------------------------------------
    def find_all(self, locator: Locator, within: Any = None) -> list[Any]:
        scope = within if within is not None else self.driver
        by, value = locator.selenium(relative=within is not None)
        try:
            return list(scope.find_elements(by, value))
        except Exception as exc:  # noqa: BLE001 - stale element or invalid selector
            if is_stop_request(exc):  # a stop/cancel is never swallowed
                raise
            if "invalid selector" in str(exc).lower():
                raise SiteLayoutError(f"invalid selector {locator}: {str(exc).splitlines()[0]}") from None
            return []

    def read(self, locator: Locator, within: Any = None) -> str | None:
        """Text (or `@attr`) of the first match that has one.

        Returns "" when elements match but all are empty (e.g. an icon link before the real one),
        and None when nothing matches at all.
        """
        matched = False
        for el in self.find_all(locator, within):
            matched = True
            try:
                if locator.attr:
                    value = el.get_attribute(locator.attr)
                else:
                    value = el.text or el.get_attribute("textContent")
            except Exception as _exc:  # noqa: BLE001 - element went stale while reading
                if is_stop_request(_exc):  # a stop/cancel is never swallowed
                    raise
                continue
            if value is not None and str(value).strip():
                return str(value)
        return "" if matched else None

    def count(self, locator: Locator) -> int:
        return len(self.find_all(locator))

    def signature(self, items: Locator) -> str:
        """Something that changes when a new page of results is shown.

        Uses the first and last card's link (or text when a card has no link). Not their HTML:
        on script-built pages every card's HTML starts with the same template attributes. Links
        rather than text: text can contain live countdowns that change every second.
        """
        cards = self.find_all(items)
        ends = ""
        if cards:
            try:
                ends = f"{self._card_key(cards[0])}|{self._card_key(cards[-1])}"
            except Exception as _exc:  # noqa: BLE001 - re-rendering right now: report "changed"
                if is_stop_request(_exc):  # a stop/cancel is never swallowed
                    raise
                ends = f"stale@{time.monotonic()}"
        return f"{len(cards)}|{self.current_url}|{ends}"

    @staticmethod
    def _card_key(card: Any) -> str:
        links = card.find_elements("xpath", ".//a[@href]")
        if links:
            return links[0].get_attribute("href") or ""
        return (card.text or "")[:200]

    # ---- waiting ----------------------------------------------------------------------------
    def wait_for_any(self, locators: list[Locator], seconds: float) -> int | None:
        """Wait until one of the locators matches; return its index, or None on timeout."""
        deadline = time.monotonic() + seconds
        while True:
            for i, loc in enumerate(locators):
                if self.find_all(loc):
                    return i
            if time.monotonic() >= deadline:
                return None
            time.sleep(_POLL)

    def wait_until(self, condition: Callable[[], bool], seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while True:
            try:
                if condition():
                    return True
            except Exception as _exc:  # noqa: BLE001 - page is re-rendering
                if is_stop_request(_exc):  # a stop/cancel is never swallowed
                    raise
                pass
            if time.monotonic() >= deadline:
                return False
            time.sleep(_POLL)

    def wait_stable(self, items: Locator, seconds: float, quiet: float = 1.0) -> bool:
        """Wait until the result cards stop changing (same signature `quiet` seconds apart).

        Script-built pages draw cards in steps; reading too early gives half-filled cards.
        """
        deadline = time.monotonic() + seconds
        last = self.signature(items)
        while time.monotonic() < deadline:
            time.sleep(quiet)
            now = self.signature(items)
            if now == last and not now.startswith("0|"):
                return True
            last = now
        return False

    # ---- actions ----------------------------------------------------------------------------
    def click(self, locator: Locator, skip_disabled: bool = False) -> bool:
        """Click the first visible match. False when there is nothing (enabled) to click."""
        for el in self.find_all(locator):
            try:
                # Scroll first: lazily rendered pages only show some elements once they are near
                # the viewport (e.g. a pager at the bottom), and is_displayed() says False until then.
                self._scroll_into_view(el)
                if not el.is_displayed():
                    continue
                if skip_disabled and self._looks_disabled(el):
                    return False
                try:
                    el.click()
                except Exception as _exc:  # noqa: BLE001 - covered by an overlay: use a JS click
                    if is_stop_request(_exc):  # a stop/cancel is never swallowed
                        raise
                    self.driver.execute_script("arguments[0].click();", el)
                return True
            except Exception as _exc:  # noqa: BLE001 - stale; try the next match
                if is_stop_request(_exc):  # a stop/cancel is never swallowed
                    raise
                continue
        return False

    def type_text(self, box: Locator, text: str, submit: Locator | None) -> None:
        """Type into the search box, then click `submit` (or press Enter)."""
        from selenium.webdriver.common.keys import Keys

        if self.wait_for_any([box], 10) is None:
            raise SiteLayoutError(f"search box not found: {box}")
        el = next((e for e in self.find_all(box) if _safe(e.is_displayed)), self.find_all(box)[0])
        self._scroll_into_view(el)
        try:
            el.clear()
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            pass
        el.send_keys(text)
        if submit is None:
            el.send_keys(Keys.ENTER)
        elif not self.click(submit):
            raise SiteLayoutError(f"search button not found: {submit}")

    def dismiss(self, popups: tuple[Locator, ...], frames: tuple[Locator, ...] = ()) -> int:
        """Click every popup/cookie button that is showing; return how many were clicked.

        `frames`: popups drawn inside a frame (e.g. a newsletter lightbox) are looked for there too.
        """
        clicked = 0
        for loc in popups:
            if self.click(loc):
                clicked += 1
                log.debug("closed popup %s", loc)
        for frame_loc in frames:
            for frame in self.find_all(frame_loc):
                try:
                    if not frame.is_displayed():
                        continue
                    self.driver.switch_to.frame(frame)
                    for loc in popups:
                        if self.click(loc):
                            clicked += 1
                            log.debug("closed popup %s in frame %s", loc, frame_loc)
                except Exception as _exc:  # noqa: BLE001 - the frame went away while we looked
                    if is_stop_request(_exc):  # a stop/cancel is never swallowed
                        raise
                    pass
                finally:
                    self.driver.switch_to.default_content()
        return clicked

    def scroll_to_bottom(self) -> None:
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

    def scroll_into_view(self, el: Any) -> None:
        self._scroll_into_view(el)

    # ---- block detection --------------------------------------------------------------------
    def raise_if_blocked(self, title_only: bool = False) -> None:
        down = self.down_reason()
        if down:
            raise SiteDownError(f"site is down or broken ({down}) at {self.current_url}")
        reason = self.block_reason(title_only)
        if reason:
            raise SiteBlockedError(f"site blocked the browser ({reason}) at {self.current_url}")

    def down_reason(self) -> str | None:
        """The page title of a server error page (e.g. "526: Invalid SSL certificate"), else None."""
        try:
            title = (self.driver.title or "").strip()
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            return None
        return title if _DOWN_TITLE.search(title) else None

    def block_reason(self, title_only: bool = False) -> str | None:
        try:
            title = (self.driver.title or "").lower()
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            return None
        for marker in _BLOCK_TITLES:
            if marker in title:
                return f"title: {marker}"
        if title_only:
            return None
        try:
            body = (self.driver.execute_script(
                "return document.body ? document.body.innerText.slice(0, 3000) : '';") or "").lower()
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            return None
        for marker in _BLOCK_TEXTS:
            if marker in body:
                return f"page text: {marker}"
        return None

    # ---- helpers ----------------------------------------------------------------------------
    def _scroll_into_view(self, el: Any) -> None:
        try:
            self.driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            pass

    @staticmethod
    def _looks_disabled(el: Any) -> bool:
        """Disabled button/link: not enabled, aria-disabled, or a 'disabled'/'disable' class
        on the element or its parent (e.g. <li class="page-item disabled"><a>Next</a></li>)."""
        def marked(node: Any) -> bool:
            classes = (node.get_attribute("class") or "").lower().split()
            return bool({"disabled", "disable"} & set(classes)) \
                or (node.get_attribute("aria-disabled") or "").lower() == "true"
        try:
            if not el.is_enabled() or marked(el):
                return True
            return marked(el.find_element("xpath", ".."))
        except Exception as _exc:  # noqa: BLE001
            if is_stop_request(_exc):  # a stop/cancel is never swallowed
                raise
            return False


def _safe(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception as _exc:  # noqa: BLE001
        if is_stop_request(_exc):  # a stop/cancel is never swallowed
            raise
        return False
