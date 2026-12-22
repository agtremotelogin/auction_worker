"""DB-free replacement for legacy `filterScripts.py` used on Stateless Workers."""

from __future__ import annotations

import contextlib
import contextvars
import re
from typing import Any

import pandas as pd

from worker_core.driver_compat import get_driver_state
# Legacy `saveImageInFolder` (scripts import it from filterScripts); see worker_core/images.py.
from worker_core.images import NO_IMAGE, configure_images, move_image_to_processed, saveImageInFolder  # noqa: F401

_ACTIVE_URL_CHECKER: contextvars.ContextVar[Any] = contextvars.ContextVar(
    "worker_active_url_checker", default=None
)
_KNOWN_URLS_FALLBACK: contextvars.ContextVar[set[str] | None] = contextvars.ContextVar(
    "worker_known_urls_fallback", default=None
)


@contextlib.contextmanager
def filter_runtime_scope(url_checker: Any = None, known_urls: set[str] | None = None):
    """Bind an IngestClient (or fallback URL set) for legacy `uniqueLotNo` calls."""
    t1 = _ACTIVE_URL_CHECKER.set(url_checker)
    t2 = _KNOWN_URLS_FALLBACK.set(known_urls)
    try:
        yield
    finally:
        _ACTIVE_URL_CHECKER.reset(t1)
        _KNOWN_URLS_FALLBACK.reset(t2)


def removeSpecialChars(mystring: Any) -> str:
    """Strip non-alphanumeric characters while preserving spaces."""
    if mystring is None:
        return ""
    if isinstance(mystring, float) and mystring != mystring:
        return ""
    return re.sub(r"[^A-Za-z0-9 ]+", "", str(mystring))


def uniqueLotNo(URL: str) -> str:
    """Check URL existence via Master HTTP API instead of direct SQL Server queries."""
    state = get_driver_state()
    if state is not None:
        state.pulse("url_check")

    clean_url = (URL or "").strip()
    if not clean_url:
        return clean_url

    checker = _ACTIVE_URL_CHECKER.get()
    if checker is not None and checker.check_url_exists(clean_url):
        return "Available"

    known = _KNOWN_URLS_FALLBACK.get()
    if known is not None and clean_url in known:
        return "Available"

    return URL


def _combine_column_masks(column_masks: list[list[bool]]) -> list[bool]:
    if not column_masks:
        return []
    if len(column_masks) == 1:
        return column_masks[0]
    return [any(flags) for flags in zip(*column_masks)]


def _filter_by_terms(
    datadf: pd.DataFrame,
    columnslist: list[str],
    terms: list[str],
    keep_on_match: bool,
) -> pd.DataFrame:
    if datadf is None or datadf.empty or not columnslist:
        return datadf

    clean_terms = [t.lower().strip() for t in terms if t and t.strip()]
    if not clean_terms:
        return datadf if not keep_on_match else datadf.iloc[0:0]

    masks: list[list[bool]] = []
    for col in columnslist:
        if col not in datadf.columns:
            continue
        col_mask: list[bool] = []
        for raw_item in datadf[col].tolist():
            text = "" if raw_item is None or (isinstance(raw_item, float) and raw_item != raw_item) else str(raw_item).lower()
            matched = any(term in text for term in clean_terms)
            col_mask.append(matched if keep_on_match else not matched)
        masks.append(col_mask)

    if not masks:
        return datadf
    return datadf[_combine_column_masks(masks)]


def findSearchItem(datadf: pd.DataFrame, keyword: str, columnslist: list[str]) -> pd.DataFrame:
    """Keep rows where any keyword token appears in any target column."""
    return _filter_by_terms(datadf, columnslist, (keyword or "").split(), keep_on_match=True)


def negitivefilter(datadf: pd.DataFrame, columnslist: list[str], negwords: list[str]) -> pd.DataFrame:
    """Exclude rows containing any negative keyword."""
    return _filter_by_terms(datadf, columnslist, negwords, keep_on_match=False)


def positivefilter(datadf: pd.DataFrame, columnslist: list[str], poswords: list[str]) -> pd.DataFrame:
    """Keep rows containing at least one positive keyword."""
    return _filter_by_terms(datadf, columnslist, poswords, keep_on_match=True)


def mandatoryfilter(datadf: pd.DataFrame, columnslist: list[str], mandword: list[str]) -> pd.DataFrame:
    """Keep rows containing at least one mandatory keyword."""
    return _filter_by_terms(datadf, columnslist, mandword, keep_on_match=True)


def filterdataframe(
    datadf: pd.DataFrame,
    columnslist: list[str],
    keyword: str,
    negitivePostiveKeyword: dict[str, tuple[list[str], list[str]]],
) -> pd.DataFrame:
    """Pre-detail filter: match search keyword and exclude negative words."""
    datadf = findSearchItem(datadf, keyword, columnslist)
    rule = (negitivePostiveKeyword or {}).get((keyword or "").lower().strip())
    if rule:
        negwords, _poswords = rule
        datadf = negitivefilter(datadf, columnslist, negwords)
    return datadf


def filterdataPosiNegiword(
    datadf: pd.DataFrame,
    columnslist: list[str],
    keyword: str,
    negitivePostiveKeyword: dict[str, tuple[list[str], list[str]]],
) -> pd.DataFrame:
    """Post-scrape positive keyword filter (fixes legacy KeyError/NameError)."""
    rule = (negitivePostiveKeyword or {}).get((keyword or "").lower().strip())
    if not rule:
        return datadf
    _negwords, poswords = rule
    if not [w for w in poswords if w and w.strip()]:
        # No positive words configured (empty `Pos`): keep all rows, as legacy did.
        return datadf
    return positivefilter(datadf, columnslist, poswords)


def filterdataPosiMandtryword(
    datadf: pd.DataFrame,
    columnslist: list[str],
    keyword: str,
    mandatoryPostiveKeyword: dict[str, Any],
) -> pd.DataFrame:
    """Post-scrape mandatory keyword filter supporting both list and tuple rule formats."""
    rule = (mandatoryPostiveKeyword or {}).get((keyword or "").lower().strip())
    if not rule:
        return datadf
    mandword = rule[0] if isinstance(rule, tuple) else rule
    if not [w for w in mandword if w and w.strip()]:
        # No mandatory words configured: keep all rows, as legacy did.
        return datadf
    return mandatoryfilter(datadf, columnslist, mandword)
