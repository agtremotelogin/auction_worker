"""Run one site from its settings: the generic replacement for a legacy site script.

    open start page -> close popups -> search -> wait for results (or "no results")
    -> for each page: read every lot card -> next page
    -> keyword pre-filter -> open detail pages -> save images -> build the table

The result is the same table a legacy script returned, so everything after it (post filters,
batches to the master, image moves, reports) works unchanged.
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import quote

import pandas as pd

from site_engine.browser import SeleniumBrowser
from site_engine.config import SiteConfig
from site_engine.errors import ConfigError, SiteLayoutError, is_stop_request
from site_engine.fields import read_fields
from site_engine.paging import PagingContext, adds_to_same_page, advance

log = logging.getLogger("site_engine")

NO_IMAGE = "Not available"
_PAGE_READ_TRIES = 3  # re-read a page whose cards are still being filled in
_PAGE_REREAD_PAUSE = 1.5  # seconds between those tries
_NO_RESULTS_RECHECK = 5.0  # seconds to wait for lots after a "no results" text, before believing it
_MAX_PAGES_WITHOUT_NEW = 2  # this many pages in a row with no new lot = the site is repeating; stop


@dataclass
class EngineServices:
    """What the engine needs from the worker. Each one is optional so the engine runs anywhere."""

    new_driver: Callable[[], Any]  # start a Chrome (the worker's tracked, compatible factory)
    prefilter: Callable[[pd.DataFrame, list[str], str], pd.DataFrame] | None = None
    is_seen: Callable[[str], bool] | None = None  # URL already in the DB?
    save_image: Callable[[str, str, str], str] | None = None  # (img_url, site, lot_no) -> image name
    pulse: Callable[[str], None] | None = None  # heartbeat while working
    make_browser: Callable[[Any], Any] = SeleniumBrowser
    # False = on a failure, leave Chrome open so the caller can save the page first (the worker's
    # failure capture does this, then closes Chrome). True = always close it here (CLI, tests).
    quit_on_error: bool = True


@dataclass
class RunStats:
    pages: int = 0
    cards: int = 0
    rows: int = 0
    skipped_cards: int = 0  # required field missing
    duplicates: int = 0
    already_seen: int = 0
    no_results: bool = False
    after_prefilter: int = 0
    detail_pages: int = 0
    detail_errors: int = 0
    seconds: float = 0.0
    skipped_reasons: dict[str, int] = field(default_factory=dict)

    def summary(self) -> str:
        parts = [f"pages={self.pages}", f"cards={self.cards}", f"rows={self.rows}"]
        for name in ("skipped_cards", "duplicates", "already_seen", "detail_pages", "detail_errors"):
            if getattr(self, name):
                parts.append(f"{name}={getattr(self, name)}")
        if self.skipped_reasons:
            parts.append("missing=" + ",".join(f"{k}:{v}" for k, v in sorted(self.skipped_reasons.items())))
        if self.no_results:
            parts.append("no_results=yes")
        parts.append(f"after_prefilter={self.after_prefilter}")
        parts.append(f"{self.seconds:.0f}s")
        return " ".join(parts)


@dataclass
class RunResult:
    raw_count: int  # lots read from the listing (legacy "raw" count)
    frame: pd.DataFrame  # final table, legacy columns
    stats: RunStats


class SiteRunner:
    """Runs one scrape unit (one site, one keyword) using a SiteConfig."""

    def __init__(
        self,
        config: SiteConfig,
        services: EngineServices,
        site_name: str | None = None,
        detail_limit: int | None = None,
    ) -> None:
        """`detail_limit`: open at most this many detail pages (developer runs; None = all)."""
        self.config = config
        self.services = services
        self.site_name = site_name or config.name
        self.detail_limit = detail_limit
        self.stats = RunStats()
        self.browser: Any = None

    # ---- public -----------------------------------------------------------------------------
    def run(self, keyword: str | None = None) -> RunResult:
        keyword = (keyword or "").strip()
        if self.config.needs_keyword and not keyword:
            raise ConfigError(f"{self.config.name}: these settings search, so a keyword is required")
        started = time.monotonic()
        self.browser = self.services.make_browser(self.services.new_driver())
        ok = False
        try:
            rows = self._collect(keyword)
            frame = self._finish(rows, keyword)
            ok = True
        finally:
            if ok or self.services.quit_on_error:
                self.browser.quit()
            self.stats.seconds = time.monotonic() - started
        log.info("site_engine %s keyword=%r: %s", self.config.name, keyword, self.stats.summary())
        return RunResult(raw_count=self.stats.rows, frame=frame, stats=self.stats)

    # ---- listing pages ----------------------------------------------------------------------
    def _collect(self, keyword: str) -> list[dict[str, str]]:
        cfg, b = self.config, self.browser
        encoded = quote(keyword, safe="")  # "hand truck" -> hand%20truck: valid in paths and queries
        start_url = cfg.start_url.replace("{keyword}", encoded)

        b.open(start_url)
        b.pause(cfg.page.settle_seconds)
        b.dismiss(cfg.page.popups, cfg.page.popup_frames)
        if cfg.search is not None:
            before = b.signature(cfg.page.items)
            if cfg.search.url:
                b.open(cfg.search.url.replace("{keyword}", encoded))
            else:
                if cfg.search.open is not None and not b.click(cfg.search.open):
                    raise SiteLayoutError(f"search opener not found: {cfg.search.open}")
                b.type_text(cfg.search.box, keyword, cfg.search.submit)
            # The start page may show cards too (e.g. featured lots): wait for the search to
            # actually change the page before reading results.
            if not b.wait_until(lambda: b.signature(cfg.page.items) != before, cfg.page.wait_seconds):
                log.info("%s: page did not visibly change after the search", cfg.name)

        if not self._wait_for_results():
            return []
        results_url = b.current_url

        rows: list[dict[str, str]] = []
        seen_urls: set[str] = set()
        page_no = 1
        pages_without_new = 0
        while True:
            self.stats.pages = page_no
            self._pulse(f"page:{page_no}")
            b.pause(cfg.page.settle_seconds)
            b.dismiss(cfg.page.popups, cfg.page.popup_frames)
            if not b.wait_stable(cfg.page.items, cfg.page.wait_seconds):
                log.info("%s: page %d kept changing; reading it anyway", cfg.name, page_no)
            urls_before = len(seen_urls)
            self._read_cards(rows, seen_urls, page_no)
            new_lots = len(seen_urls) - urls_before  # lots already in the DB count too (skip_seen)
            pages_without_new = 0 if new_lots or adds_to_same_page(cfg) else pages_without_new + 1
            if pages_without_new >= _MAX_PAGES_WITHOUT_NEW:
                log.info("%s: pages %d-%d added no new lot; stopping", cfg.name,
                         page_no - pages_without_new + 1, page_no)
                break
            if page_no >= cfg.paging.max_pages:
                if cfg.paging.type != "none":
                    log.warning("%s: stopped at paging.max_pages=%d", cfg.name, cfg.paging.max_pages)
                break
            ctx = PagingContext(b, cfg, page_no, start_url, results_url, encoded)
            moved = advance(ctx)
            b.raise_if_blocked(title_only=True)  # a check page instead of the next page: fail, not "last page"
            if not moved:
                break
            page_no += 1
        self.stats.rows = len(rows)
        return rows

    def _wait_for_results(self) -> bool:
        """True = cards are showing, False = the site says "no results". Raises if neither shows."""
        page, b = self.config.page, self.browser
        found = b.wait_for_any([page.items, *page.no_results], page.wait_seconds)
        if found is None:
            b.raise_if_blocked()
            raise SiteLayoutError(
                f"no lot cards ({page.items}) and no 'no results' marker after {page.wait_seconds:.0f}s"
                f" at {b.current_url}"
            )
        b.dismiss(page.popups, page.popup_frames)
        if found > 0:
            # Some sites show their "no results" text while the results load: give the lots a moment.
            if b.wait_for_any([page.items], _NO_RESULTS_RECHECK) is not None:
                return True
            self.stats.no_results = True
            return False
        return True

    def _read_page_values(self) -> tuple[int, list[dict[str, str]], dict[str, int]]:
        """Read every card on the current page.

        Script-built pages may show empty card templates first and fill them in later; if some
        cards miss a required field, wait and read the page again (best of 3 tries).
        Returns (number of cards, values of complete cards, {missing fields: count}).
        """
        cfg, b = self.config, self.browser
        best: tuple[int, list[dict[str, str]], dict[str, int]] | None = None
        for attempt in range(_PAGE_READ_TRIES):
            if attempt:
                b.pause(_PAGE_REREAD_PAUSE)
            cards = b.find_all(cfg.page.items)
            complete: list[dict[str, str]] = []
            reasons: dict[str, int] = {}
            for card in cards:
                if cfg.page.scroll_cards:
                    b.scroll_into_view(card)
                values, missing = read_fields(cfg.fields, b.read, card)
                if missing:
                    key = ",".join(missing)
                    reasons[key] = reasons.get(key, 0) + 1
                else:
                    complete.append(values)
            result = (len(cards), complete, reasons)
            if best is None or len(complete) > len(best[1]):
                best = result
            if not reasons:
                break
        assert best is not None
        return best

    def _read_cards(self, rows: list[dict[str, str]], seen_urls: set[str], page_no: int) -> None:
        cfg = self.config
        card_count, page_values, reasons = self._read_page_values()
        if adds_to_same_page(cfg):
            self.stats.cards = card_count
        else:
            self.stats.cards += card_count
        skipped = card_count - len(page_values)
        for key, n in reasons.items():
            self.stats.skipped_reasons[key] = self.stats.skipped_reasons.get(key, 0) + n
        added = 0
        for values in page_values:
            url = values.get("URL", "")
            if url in seen_urls:
                if not adds_to_same_page(cfg):  # load_more/scroll show earlier cards again: normal
                    self.stats.duplicates += 1
                continue
            seen_urls.add(url)
            if cfg.output.skip_seen and self.services.is_seen and url and self.services.is_seen(url):
                self.stats.already_seen += 1
                continue
            rows.append(values)
            added += 1
        self.stats.skipped_cards += skipped
        if card_count and skipped == card_count:
            raise SiteLayoutError(
                f"page {page_no}: all {card_count} cards are missing required field(s) "
                f"{sorted(reasons)}; the card layout probably changed"
            )
        log.debug("%s page %d: %d cards, %d new rows", cfg.name, page_no, card_count, added)

    # ---- after the listing ------------------------------------------------------------------
    def _finish(self, rows: list[dict[str, str]], keyword: str) -> pd.DataFrame:
        cfg = self.config
        frame = pd.DataFrame(rows)
        if frame.empty:
            return pd.DataFrame(columns=list(cfg.output.columns))

        if cfg.output.prefilter and keyword and self.services.prefilter:
            frame = self.services.prefilter(frame, list(cfg.output.prefilter), keyword)
        self.stats.after_prefilter = len(frame)
        if frame.empty:
            return pd.DataFrame(columns=list(cfg.output.columns))

        if cfg.detail is not None:
            frame = self._read_detail_pages(frame)
        frame = frame.fillna("")  # rows without a detail value: empty, never NaN
        if cfg.output.images:
            frame["imageName"] = [self._save_image(r) for r in frame.to_dict("records")]
        for col in cfg.output.quoted:
            if col in frame.columns:
                frame[col] = frame[col].map(_legacy_quoted)
        for col in cfg.output.columns:
            if col not in frame.columns:
                frame[col] = ""
        return frame[list(cfg.output.columns)].reset_index(drop=True)

    def _read_detail_pages(self, frame: pd.DataFrame) -> pd.DataFrame:
        detail, b = self.config.detail, self.browser
        assert detail is not None
        out = []
        for row in frame.to_dict("records"):
            known = {k: ("" if v is None else str(v)) for k, v in row.items()}
            if self.detail_limit is not None and self.stats.detail_pages >= self.detail_limit:
                out.append(row)
                continue
            self.stats.detail_pages += 1
            self._pulse(f"detail:{self.stats.detail_pages}")
            try:
                b.open(known.get("URL", ""))
                if detail.wait_for is not None:
                    b.wait_for_any([detail.wait_for], self.config.page.wait_seconds)
                b.pause(detail.settle_seconds)
                b.dismiss(self.config.page.popups, self.config.page.popup_frames)
                for loc in detail.before:
                    if b.click(loc):
                        b.pause(detail.settle_seconds)
                values, _missing = read_fields(detail.fields, b.read, None, known=known)
                row.update({k: v for k, v in values.items() if v})  # empty = keep the card's value
            except SiteLayoutError:
                raise  # blocked mid-run: stop, the run can't be trusted
            except Exception as exc:  # noqa: BLE001 - one bad lot page must not lose the others
                if is_stop_request(exc):  # a stop/cancel is never swallowed
                    raise
                self.stats.detail_errors += 1
                log.warning("%s: detail page failed for %s: %s", self.config.name, known.get("URL"), exc)
            out.append(row)
        if self.stats.detail_pages and self.stats.detail_errors == self.stats.detail_pages:
            raise SiteLayoutError(f"all {self.stats.detail_pages} detail pages failed; see the worker log")
        return pd.DataFrame(out)

    def _save_image(self, row: dict[str, Any]) -> str:
        img, lot = str(row.get("Img_URL") or ""), str(row.get("Lot_No") or "")
        if not self.services.save_image or not img.startswith(("http://", "https://")):
            return NO_IMAGE
        try:
            return self.services.save_image(img, self.site_name, lot) or NO_IMAGE
        except Exception as exc:  # noqa: BLE001 - an image must never fail the lot
            if is_stop_request(exc):  # a stop/cancel is never swallowed
                raise
            log.debug("image download failed for %s: %s", img, exc)
            return NO_IMAGE

    def _pulse(self, label: str) -> None:
        if self.services.pulse:
            self.services.pulse(label)


_SPECIAL = re.compile(r"[^A-Za-z0-9 ]+")


def _legacy_quoted(value: Any) -> Any:
    """Legacy format for Item_Name/Description: special characters removed, wrapped in quotes."""
    if value is None or (isinstance(value, float) and value != value):
        return ""
    text = str(value)
    if not text or text == "N/A":
        return text
    cleaned = _SPECIAL.sub("", text).strip()
    return f'"{cleaned}"' if cleaned.strip() else ""  # only special characters (e.g. "*******") -> empty
