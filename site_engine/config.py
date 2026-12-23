"""Read and validate a site's settings file (TOML).

A settings file describes *where things are* on one site; the engine does the rest.
See site_configs/README.md for the format with examples. Everything is checked when the file is
loaded, so a typo fails fast with a clear message instead of halfway through a scrape.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from site_engine.errors import ConfigError
from site_engine.hooks import HOOKS
from site_engine.locator import Locator, parse_locator, parse_locators

# Column order every legacy script returned (and the ingest side expects).
STANDARD_COLUMNS = (
    "Lot_No", "Item_Name", "Description", "Location", "Auction_Type",
    "AuctionDate", "Auctioneer", "URL", "Img_URL", "imageName",
)
OUTPUT_FIELDS = tuple(c for c in STANDARD_COLUMNS if c != "imageName")  # imageName is made by the engine
PIPELINES = ("keyword", "alldata")
PAGING_TYPES = ("none", "next_click", "url_param", "page_links", "load_more", "scroll")
_MAX_EXTENDS_DEPTH = 5


@dataclass(frozen=True)
class FieldSpec:
    """How to get one value. Exactly one source: `find` (selectors), `source` (other fields) or `value`."""

    name: str
    find: tuple[Locator, ...] = ()
    source: tuple[str, ...] | None = None  # `from`: the first of these fields that has a value
    value: str | None = None
    regex: re.Pattern[str] | None = None
    date_formats: tuple[str, ...] = ()
    date_output: str = "%m/%d/%Y"
    hook: str | None = None
    default: str = ""
    required: bool = False


@dataclass(frozen=True)
class SearchSpec:
    open: Locator | None = None  # click this first when the search box is hidden behind a button
    box: Locator | None = None  # type the keyword here...
    submit: Locator | None = None  # ...then click this (None = press Enter)
    url: str | None = None  # ...or open this URL with {keyword}


@dataclass(frozen=True)
class PageSpec:
    items: Locator
    no_results: tuple[Locator, ...] = ()
    popups: tuple[Locator, ...] = ()
    popup_frames: tuple[Locator, ...] = ()  # frames (e.g. newsletter lightboxes) to look for `popups` in too
    wait_seconds: float = 20.0
    settle_seconds: float = 1.0
    scroll_cards: bool = False  # scroll each card into view (sites that lazy-load images)


@dataclass(frozen=True)
class PagingSpec:
    type: str = "none"
    next: tuple[Locator, ...] = ()  # next_click; page_links: optional, with {page}
    url: str | None = None  # url_param: "{start_url}&page={page}"
    first_page: int = 1  # url_param / page_links: number of the first page
    button: Locator | None = None  # load_more
    max_pages: int = 50
    wait_seconds: float = 15.0


@dataclass(frozen=True)
class DetailSpec:
    fields: dict[str, FieldSpec]
    before: tuple[Locator, ...] = ()  # clicked (if present) before reading, e.g. a tab
    wait_for: Locator | None = None
    settle_seconds: float = 1.0


@dataclass(frozen=True)
class OutputSpec:
    columns: tuple[str, ...] = STANDARD_COLUMNS
    prefilter: tuple[str, ...] = ()  # columns for the legacy keyword pre-filter; () = off
    images: bool = False  # download lot images (legacy keyword scripts did)
    skip_seen: bool = False  # skip lots whose URL is already in the DB (legacy All Data)
    quoted: tuple[str, ...] = ("Item_Name", "Description")  # legacy: special chars removed + "..."


@dataclass(frozen=True)
class SiteConfig:
    name: str
    pipeline: str
    path: Path
    start_url: str
    page: PageSpec
    fields: dict[str, FieldSpec]
    search: SearchSpec | None = None
    paging: PagingSpec = field(default_factory=PagingSpec)
    detail: DetailSpec | None = None
    output: OutputSpec = field(default_factory=OutputSpec)
    enabled: bool = True
    notes: str = ""

    @property
    def needs_keyword(self) -> bool:
        return self.search is not None or "{keyword}" in self.start_url


# --------------------------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------------------------

def load_site_config(path: Path, pipeline: str, root: Path | None = None) -> SiteConfig:
    """Load `path` (merged with its `extends` templates) and validate it."""
    path = Path(path)
    if pipeline not in PIPELINES:
        raise ConfigError(f"unknown pipeline {pipeline!r} (expected one of {PIPELINES})")
    root = Path(root) if root else path.parent.parent
    raw = _load_with_extends(path, root, depth=0, seen=())
    try:
        return _build(raw, path, pipeline)
    except ConfigError as exc:
        raise ConfigError(f"{_short(path, root)}: {exc}") from None


def _load_with_extends(path: Path, root: Path, depth: int, seen: tuple[Path, ...]) -> dict[str, Any]:
    if depth > _MAX_EXTENDS_DEPTH:
        raise ConfigError(f"{path}: 'extends' nested more than {_MAX_EXTENDS_DEPTH} levels")
    if path in seen:
        raise ConfigError(f"{path}: 'extends' loop")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"settings file not found: {path}") from None
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{_short(path, root)}: not valid TOML: {exc}") from None
    parent = data.pop("extends", None)
    if parent is None:
        return data
    if not isinstance(parent, str):
        raise ConfigError(f"{_short(path, root)}: 'extends' must be a path like \"platforms/name\"")
    parent_path = (root / parent).with_suffix(".toml")
    base = _load_with_extends(parent_path, root, depth + 1, seen + (path,))
    return _deep_merge(base, data)


def _deep_merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, val in over.items():
        if isinstance(val, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(out[key], val)
        else:
            out[key] = val
    return out


def _short(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


# --------------------------------------------------------------------------------------------
# Building / validation
# --------------------------------------------------------------------------------------------

_TOP_KEYS = {"site", "enabled", "notes", "base_url", "start_url", "search", "page", "fields",
             "paging", "detail", "output"}


def _build(raw: dict[str, Any], path: Path, pipeline: str) -> SiteConfig:
    _check_keys(raw, _TOP_KEYS, "top level")
    base_url = str(raw.get("base_url", "")).rstrip("/")

    def expand(text: str) -> str:
        return text.replace("{base_url}", base_url)

    start_url = expand(_req_str(raw, "start_url", "top level"))
    if "{base_url}" in start_url or not start_url.startswith(("http://", "https://")):
        raise ConfigError("start_url must be a full http(s) address (set base_url if you use {base_url})")

    search = _build_search(raw.get("search"), expand)
    page = _build_page(_req_table(raw, "page"))
    fields = _build_fields(_req_table(raw, "fields"), "fields")
    paging = _build_paging(raw.get("paging", {}), expand)
    detail = _build_detail(raw.get("detail"))
    output = _build_output(raw.get("output", {}), pipeline)

    if "URL" not in fields:
        raise ConfigError("fields.URL is required (it identifies each lot)")
    _check_from(fields, available=set(), where="fields")
    if detail:
        _check_from(detail.fields, available=set(fields), where="detail.fields")

    keyword_in_start = "{keyword}" in start_url
    if pipeline == "keyword" and search is None and not keyword_in_start:
        raise ConfigError("keyword settings need a [search] table or {keyword} in start_url")
    if pipeline == "alldata" and (search is not None or keyword_in_start):
        raise ConfigError("All Data settings must not search for a keyword")
    if paging.type == "url_param" and not paging.url:
        raise ConfigError("paging.url is required for type = \"url_param\"")
    if paging.type == "next_click" and not paging.next:
        raise ConfigError("paging.next is required for type = \"next_click\"")
    if paging.type == "load_more" and not paging.button:
        raise ConfigError("paging.button is required for type = \"load_more\"")

    return SiteConfig(
        name=str(raw.get("site") or path.stem),
        pipeline=pipeline,
        path=path,
        start_url=start_url,
        search=search,
        page=page,
        fields=fields,
        paging=paging,
        detail=detail,
        output=output,
        enabled=_bool(raw.get("enabled", True), "enabled"),
        notes=str(raw.get("notes", "")),
    )


def _build_search(raw: Any, expand) -> SearchSpec | None:
    if raw is None:
        return None
    raw = _table(raw, "search")
    _check_keys(raw, {"open", "box", "submit", "url"}, "search")
    if "url" in raw:
        url = expand(_req_str(raw, "url", "search"))
        if "{keyword}" not in url:
            raise ConfigError("search.url must contain {keyword}")
        return SearchSpec(url=url)
    box = parse_locator(_req_str(raw, "box", "search"), "search.box")
    submit_raw = raw.get("submit", "enter")
    submit = None if submit_raw == "enter" else parse_locator(str(submit_raw), "search.submit")
    opener = parse_locator(_req_str(raw, "open", "search"), "search.open") if "open" in raw else None
    return SearchSpec(open=opener, box=box, submit=submit)


def _build_page(raw: dict[str, Any]) -> PageSpec:
    _check_keys(raw, {"items", "no_results", "popups", "popup_frames", "wait_seconds", "settle_seconds", "scroll_cards"}, "page")
    return PageSpec(
        items=parse_locator(_req_str(raw, "items", "page"), "page.items"),
        no_results=parse_locators(raw["no_results"], "page.no_results") if "no_results" in raw else (),
        popups=parse_locators(raw["popups"], "page.popups") if raw.get("popups") else (),
        popup_frames=parse_locators(raw["popup_frames"], "page.popup_frames") if raw.get("popup_frames") else (),
        wait_seconds=_num(raw.get("wait_seconds", 20), "page.wait_seconds", 1, 180),
        settle_seconds=_num(raw.get("settle_seconds", 1), "page.settle_seconds", 0, 60),
        scroll_cards=_bool(raw.get("scroll_cards", False), "page.scroll_cards"),
    )


def _build_paging(raw: Any, expand) -> PagingSpec:
    raw = _table(raw, "paging")
    _check_keys(raw, {"type", "next", "url", "first_page", "button", "max_pages", "wait_seconds"}, "paging")
    kind = str(raw.get("type", "none"))
    if kind not in PAGING_TYPES:
        raise ConfigError(f"paging.type {kind!r} is not one of {PAGING_TYPES}")
    url = expand(str(raw["url"])) if "url" in raw else None
    if url is not None and "{page}" not in url:
        raise ConfigError("paging.url must contain {page}")
    return PagingSpec(
        type=kind,
        next=parse_locators(raw["next"], "paging.next") if "next" in raw else (),
        url=url,
        first_page=int(_num(raw.get("first_page", 1), "paging.first_page", 0, 10)),
        button=parse_locator(str(raw["button"]), "paging.button") if "button" in raw else None,
        max_pages=int(_num(raw.get("max_pages", 50), "paging.max_pages", 1, 2000)),
        wait_seconds=_num(raw.get("wait_seconds", 15), "paging.wait_seconds", 1, 180),
    )


def _build_detail(raw: Any) -> DetailSpec | None:
    if raw is None:
        return None
    raw = _table(raw, "detail")
    _check_keys(raw, {"fields", "before", "wait_for", "settle_seconds"}, "detail")
    fields = _build_fields(_req_table(raw, "fields", "detail"), "detail.fields")
    return DetailSpec(
        fields=fields,
        before=parse_locators(raw["before"], "detail.before") if raw.get("before") else (),
        wait_for=parse_locator(str(raw["wait_for"]), "detail.wait_for") if "wait_for" in raw else None,
        settle_seconds=_num(raw.get("settle_seconds", 1), "detail.settle_seconds", 0, 60),
    )


def _build_output(raw: Any, pipeline: str) -> OutputSpec:
    raw = _table(raw, "output")
    _check_keys(raw, {"columns", "prefilter", "images", "skip_seen", "quoted"}, "output")
    keyword = pipeline == "keyword"
    columns = _str_list(raw.get("columns", list(STANDARD_COLUMNS)), "output.columns")
    unknown = [c for c in columns if c not in STANDARD_COLUMNS]
    if unknown:
        raise ConfigError(f"output.columns: unknown column(s) {unknown}; allowed: {list(STANDARD_COLUMNS)}")
    prefilter = _str_list(raw.get("prefilter", ["Item_Name"] if keyword else []), "output.prefilter")
    if not keyword and prefilter:
        raise ConfigError("output.prefilter only applies to keyword settings")
    return OutputSpec(
        columns=tuple(columns),
        prefilter=tuple(prefilter),
        images=_bool(raw.get("images", keyword), "output.images"),
        skip_seen=_bool(raw.get("skip_seen", not keyword), "output.skip_seen"),
        quoted=tuple(_str_list(raw.get("quoted", ["Item_Name", "Description"]), "output.quoted")),
    )


_FIELD_KEYS = {"find", "from", "value", "regex", "date", "date_output", "hook", "default", "required"}


def _build_fields(raw: dict[str, Any], where: str) -> dict[str, FieldSpec]:
    out: dict[str, FieldSpec] = {}
    for name, spec in raw.items():
        if name not in OUTPUT_FIELDS and not name.startswith("_"):
            raise ConfigError(
                f"{where}.{name}: unknown field; use one of {list(OUTPUT_FIELDS)} "
                "or a helper name starting with '_'"
            )
        out[name] = _build_field(name, spec, f"{where}.{name}")
    return out


def _build_field(name: str, spec: Any, where: str) -> FieldSpec:
    if isinstance(spec, (str, list)):
        return FieldSpec(name=name, find=parse_locators(spec, where))
    spec = _table(spec, where)
    _check_keys(spec, _FIELD_KEYS, where)
    sources = [k for k in ("find", "from", "value") if k in spec]
    if len(sources) != 1:
        raise ConfigError(f"{where}: give exactly one of find / from / value")
    regex = None
    if "regex" in spec:
        try:
            regex = re.compile(str(spec["regex"]))
        except re.error as exc:
            raise ConfigError(f"{where}.regex: invalid regular expression: {exc}") from None
    hook = spec.get("hook")
    if hook is not None and hook not in HOOKS:
        raise ConfigError(f"{where}.hook: unknown hook {hook!r}; available: {sorted(HOOKS)}")
    return FieldSpec(
        name=name,
        find=parse_locators(spec["find"], f"{where}.find") if "find" in spec else (),
        source=tuple(_str_list(spec["from"], f"{where}.from")) if "from" in spec else None,
        value=str(spec["value"]) if "value" in spec else None,
        regex=regex,
        date_formats=tuple(_str_list(spec.get("date", []), f"{where}.date")),
        date_output=str(spec.get("date_output", "%m/%d/%Y")),
        hook=hook,
        default=str(spec.get("default", "")),
        required=_bool(spec.get("required", False), f"{where}.required"),
    )


def _check_from(fields: dict[str, FieldSpec], available: set[str], where: str) -> None:
    """`from` must name a field that is already known when this one is read.

    Fields with `find`/`value` are read first, then `from` fields in the order they are listed.
    Detail fields may also use any card field (`available`).
    """
    known = set(available) | {n for n, s in fields.items() if s.source is None}
    for name, spec in fields.items():
        if spec.source is None:
            continue
        for source in spec.source:
            if source not in known:
                raise ConfigError(
                    f"{where}.{name}: from = \"{source}\" must be a field read before it "
                    "(a card field, or a 'from' field listed above)"
                )
        known.add(name)


# ---- small validators -----------------------------------------------------------------------

def _check_keys(raw: dict[str, Any], allowed: set[str], where: str) -> None:
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise ConfigError(f"{where}: unknown setting(s) {unknown}; allowed: {sorted(allowed)}")


def _table(value: Any, where: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ConfigError(f"{where}: expected a table")
    return value


def _req_table(raw: dict[str, Any], key: str, where: str = "top level") -> dict[str, Any]:
    if key not in raw:
        raise ConfigError(f"{where}: [{key}] is required")
    return _table(raw[key], key)


def _req_str(raw: dict[str, Any], key: str, where: str) -> str:
    val = raw.get(key)
    if not isinstance(val, str) or not val.strip():
        raise ConfigError(f"{where}: '{key}' is required")
    return val.strip()


def _str_list(value: Any, where: str) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return list(value)
    raise ConfigError(f"{where}: expected a list of texts")


def _num(value: Any, where: str, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not (low <= value <= high):
        raise ConfigError(f"{where}: expected a number between {low} and {high}")
    return float(value)


def _bool(value: Any, where: str) -> bool:
    if not isinstance(value, bool):
        raise ConfigError(f"{where}: expected true or false")
    return value
