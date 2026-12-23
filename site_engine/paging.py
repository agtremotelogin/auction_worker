"""Move from one page of results to the next.

Each paging type is one small function: `advance(ctx) -> bool` (True = a new page is showing).
The engine stops when advance returns False, or when `paging.max_pages` is reached.

    none        one page only
    next_click  click a "Next" button/link until it is gone or disabled
    url_param   open the next URL: paging.url with {page} (also {results_url}, {start_url}, {keyword})
    page_links  click the next page number: link "2", "3", ... or paging.next with {page}
    load_more   click a "Load more" button; new cards are added to the same page
    scroll      scroll down; new cards are added to the same page
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable

from site_engine.config import SiteConfig
from site_engine.locator import Locator

log = logging.getLogger("site_engine")

# A pager is often drawn after the cards (slow pages, busy machine). Keep trying this long before
# deciding there is no next page; on a real last page this is the only cost.
_FIND_NEXT_SECONDS = 8.0


@dataclass
class PagingContext:
    browser: Any
    config: SiteConfig
    page_no: int  # page currently shown, 1-based
    start_url: str  # start URL with the keyword filled in
    results_url: str  # URL of results page 1 (after the search)
    keyword: str  # URL-encoded keyword ("" for All Data)


def advance(ctx: PagingContext) -> bool:
    return _ADVANCE[ctx.config.paging.type](ctx)


def adds_to_same_page(config: SiteConfig) -> bool:
    """load_more / scroll keep earlier cards on the page (the engine re-reads and de-duplicates)."""
    return config.paging.type in ("load_more", "scroll")


def _none(ctx: PagingContext) -> bool:
    return False


def _next_click(ctx: PagingContext) -> bool:
    before = ctx.browser.signature(ctx.config.page.items)
    clicked: list[Locator] = []

    def click_next() -> bool:
        for loc in ctx.config.paging.next:
            if ctx.browser.click(loc, skip_disabled=True):
                clicked.append(loc)
                return True
        return False

    if not ctx.browser.wait_until(click_next, _FIND_NEXT_SECONDS):
        log.info("no enabled Next button on page %d; it is the last page", ctx.page_no)
        return False
    return _wait_for_change(ctx, before, f"after clicking {clicked[0]}")


def _url_param(ctx: PagingContext) -> bool:
    paging = ctx.config.paging
    page_value = paging.first_page + ctx.page_no  # the page after the current one
    url = (paging.url or "").replace("{page}", str(page_value)) \
        .replace("{results_url}", ctx.results_url).replace("{start_url}", ctx.start_url) \
        .replace("{keyword}", ctx.keyword)
    ctx.browser.open(url)
    page = ctx.config.page
    found = ctx.browser.wait_for_any([page.items, *page.no_results], paging.wait_seconds)
    return found == 0  # items showing; no-results marker or timeout = past the last page


def _page_links(ctx: PagingContext) -> bool:
    """Click the control for the next page number: a link "2", "3", ... by default, or
    paging.next with {page} filled in (e.g. "xpath://button[normalize-space()='{page}']")."""
    before = ctx.browser.signature(ctx.config.page.items)
    number = str(ctx.page_no + 1)
    targets = [Locator(loc.kind, loc.value.replace("{page}", number), loc.attr) for loc in ctx.config.paging.next] \
        or [Locator(kind="link", value=number)]

    def click_number() -> bool:
        return any(ctx.browser.click(loc, skip_disabled=True) for loc in targets)

    if not ctx.browser.wait_until(click_number, _FIND_NEXT_SECONDS):
        log.info("no control for page %s; page %d is the last page", number, ctx.page_no)
        return False
    return _wait_for_change(ctx, before, f"after clicking page {ctx.page_no + 1}")


def _load_more(ctx: PagingContext) -> bool:
    items = ctx.config.page.items
    count = ctx.browser.count(items)
    button = ctx.config.paging.button
    if button is None or not ctx.browser.click(button, skip_disabled=True):
        return False
    return ctx.browser.wait_until(lambda: ctx.browser.count(items) > count, ctx.config.paging.wait_seconds)


def _scroll(ctx: PagingContext) -> bool:
    items = ctx.config.page.items
    count = ctx.browser.count(items)
    ctx.browser.scroll_to_bottom()
    return ctx.browser.wait_until(lambda: ctx.browser.count(items) > count, ctx.config.paging.wait_seconds)


def _wait_for_change(ctx: PagingContext, before: str, what: str) -> bool:
    changed = ctx.browser.wait_until(
        lambda: ctx.browser.signature(ctx.config.page.items) != before, ctx.config.paging.wait_seconds
    )
    if not changed:
        log.info("results did not change %s; treating page %d as the last page", what, ctx.page_no)
    return changed


_ADVANCE: dict[str, Callable[[PagingContext], bool]] = {
    "none": _none,
    "next_click": _next_click,
    "url_param": _url_param,
    "page_links": _page_links,
    "load_more": _load_more,
    "scroll": _scroll,
}
