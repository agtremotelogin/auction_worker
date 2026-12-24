"""Signature-safe loader and runtime adapter for legacy Scripts/ and AllDataScript/ modules."""

from __future__ import annotations

import configparser
import importlib.util
import inspect
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any, Callable

import pandas as pd

from site_engine import EngineServices, SiteConfig, SiteRunner, find_site_config
from worker_core import worker_filters
from worker_core.config import WorkerSettings
from worker_core.contracts import FilterRuleSet, ScrapeUnitTask
from worker_core.driver_compat import driver_execution_scope, install_selenium_compat
from worker_core.failure_capture import make_failure_capture
from worker_core.ingest_client import BatchFlusher, IngestClient

_MANDATORY_KEYWORDS = {"plate", "paper", "oxygen", "sheet"}
_CONFIG_SHIM_INSTALLED = False


@dataclass
class ScrapeExecutionStats:
    """Summary counters produced by executing one legacy scrape unit."""

    raw_count: int
    filtered_count: int
    inserted_count: int
    batches_sent: int
    last_url: str | None = None


def install_runtime_shims(
    settings: WorkerSettings,
    install_selenium: bool = True,
) -> Path:
    """Install DB-free `filterScripts`, virtual `expert.properties`, `path` fallback, and Selenium shims."""
    global _CONFIG_SHIM_INSTALLED

    # 1. Alias `filterScripts` -> DB-free `worker_filters`
    sys.modules["filterScripts"] = worker_filters
    worker_filters.configure_images(settings.image_dir or settings.worker_root_dir / "data")

    # 2. Provide `path` fallback if legacy `path.py` package isn't installed
    if "path" not in sys.modules:
        try:
            import path  # type: ignore # noqa: F401
        except ImportError:
            shim_path_mod = ModuleType("path")
            shim_path_mod.Path = Path  # type: ignore[attr-defined]
            sys.modules["path"] = shim_path_mod

    # 3. Create isolated worker scratch dirs and shim `expert.properties` reads
    scratch_root = Path(tempfile.gettempdir()) / "auction_worker_scratch"
    raw_dir = scratch_root / "raw"
    processed_dir = scratch_root / "processed"
    backup_dir = scratch_root / "backup"
    for d in (scratch_root, raw_dir, processed_dir, backup_dir):
        d.mkdir(parents=True, exist_ok=True)

    if not _CONFIG_SHIM_INSTALLED:
        orig_read = configparser.RawConfigParser.read

        def _shim_read(self, filenames: Any, encoding: str | None = None):
            targets = [filenames] if isinstance(filenames, (str, Path)) else list(filenames)
            if any("expert.properties" in str(f) for f in targets):
                if not self.has_section("GlobalConfig"):
                    self.add_section("GlobalConfig")
                self.set("GlobalConfig", "expert.global.datafloder.path", str(scratch_root) + "/")
                self.set("GlobalConfig", "expert.global.datafloder.raw.path", str(raw_dir) + "/")
                self.set("GlobalConfig", "expert.global.datafloder.processed.path", str(processed_dir) + "/")
                self.set("GlobalConfig", "expert.global.datafloder.processed.backup.path", str(backup_dir) + "/")
                self.set("GlobalConfig", "expert.global.chromedriver.path", settings.chromedriver_path or "")
                return [str(f) for f in targets]
            return orig_read(self, filenames, encoding=encoding)

        configparser.RawConfigParser.read = _shim_read  # type: ignore[method-assign]
        _CONFIG_SHIM_INSTALLED = True

    # 4. Install Selenium 4 compatibility & Selenium-3 finder shims (if selenium is available)
    if install_selenium:
        try:
            install_selenium_compat(
                headless=settings.headless,
                chrome_binary_path=settings.chrome_binary_path,
                chromedriver_path=settings.chromedriver_path,
            )
        except ImportError:
            pass

    return scratch_root


def _find_script_file(folder: Path, script_name: str) -> Path:
    """Resolve a script filename in `folder` (supporting .py suffix and case-insensitive match)."""
    stem = script_name[:-3] if script_name.lower().endswith(".py") else script_name
    exact = folder / f"{stem}.py"
    if exact.is_file():
        return exact

    lower_target = f"{stem.lower()}.py"
    if folder.is_dir():
        for candidate in folder.iterdir():
            if candidate.is_file() and candidate.name.lower() == lower_target:
                return candidate

    raise ModuleNotFoundError(f"Scraper module '{stem}.py' not found in {folder}")


def load_scraper_callable(script_folder: Path, script_name: str) -> tuple[ModuleType, Callable[..., Any]]:
    """Load a legacy scraper module under a namespace-safe name and return its entrypoint function."""
    script_path = _find_script_file(script_folder, script_name)
    stem = script_path.stem
    mod_name = f"legacy_scraper_{script_folder.name}_{stem}"

    if mod_name in sys.modules:
        mod = sys.modules[mod_name]
    else:
        spec = importlib.util.spec_from_file_location(mod_name, script_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load spec for {script_path}")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)

    fn = getattr(mod, stem, None)
    if callable(fn):
        return mod, fn

    # Case-insensitive or sole top-level function fallback (e.g. BidSpotterUK -> BidSpoterUK)
    for attr_name, attr_val in vars(mod).items():
        if callable(attr_val) and getattr(attr_val, "__module__", None) == mod_name:
            if attr_name.lower() == stem.lower():
                return mod, attr_val

    for attr_val in vars(mod).values():
        if callable(attr_val) and getattr(attr_val, "__module__", None) == mod_name:
            return mod, attr_val

    raise AttributeError(f"No callable scraper entrypoint found in {script_path}")


def invoke_scraper_callable(
    fn: Callable[..., Any],
    task: ScrapeUnitTask,
    neg_pos_rules: dict[str, tuple[list[str], list[str]]],
) -> tuple[int, pd.DataFrame]:
    """Invoke a legacy scraper function matching its exact parameter arity."""
    params = list(inspect.signature(fn).parameters.keys())
    arity = len(params)

    if task.pipeline == "alldata":
        raw_result = fn("", "", "")
    elif task.site_link_url:
        raw_result = fn(task.keyword or "", task.site_link_url, "", "")
    elif arity >= 6:
        raw_result = fn(task.keyword or "", task.site_name, neg_pos_rules, "", "", "")
    elif arity == 5:
        raw_result = fn(task.keyword or "", neg_pos_rules, "", "", "")
    elif arity == 4:
        raw_result = fn(task.keyword or "", neg_pos_rules, "", "")
    elif arity == 1:
        raw_result = fn(task.keyword or "")
    else:
        raise TypeError(f"Unsupported scraper signature {fn.__name__}({', '.join(params)})")

    if raw_result is None:
        return 0, pd.DataFrame()

    if isinstance(raw_result, pd.DataFrame):
        return len(raw_result), raw_result

    if isinstance(raw_result, (list, tuple)):
        if len(raw_result) == 3:
            raw_len, _final_len, df = raw_result
            if isinstance(df, pd.DataFrame):
                return int(raw_len or 0), df
            return int(raw_len or 0), pd.DataFrame()
        if len(raw_result) == 2:
            raw_len, df = raw_result
            if isinstance(df, pd.DataFrame):
                return int(raw_len or 0), df
            return int(raw_len or 0), pd.DataFrame()

    return 0, pd.DataFrame()


def apply_post_scrape_filters(
    df: pd.DataFrame,
    task: ScrapeUnitTask,
) -> pd.DataFrame:
    """Apply Master-equivalent post-scrape keyword filters on the worker."""
    if df is None or df.empty:
        return pd.DataFrame()
    # Legacy applied post-scrape filters only to the keyword pipeline (not cloud, all-data,
    # or multiAuctionLink units).
    if task.pipeline != "keyword" or task.site_link_url or not task.keyword:
        return df

    rules: FilterRuleSet = task.filter_rules or FilterRuleSet()
    cols = [c for c in ("Item_Name", "Description") if c in df.columns]
    if not cols:
        return df

    if task.keyword.lower().strip() in _MANDATORY_KEYWORDS:
        return worker_filters.filterdataPosiMandtryword(df, cols, task.keyword, rules.mandatory)
    return worker_filters.filterdataPosiNegiword(df, cols, task.keyword, rules.negative_positive)


def site_engine_config(task: ScrapeUnitTask, settings: WorkerSettings) -> "SiteConfig | None":
    """Settings for the site engine, or None to run the legacy script.

    Sub-link units (`site_link_url`, legacy multiAuctionLink) always use the legacy script.
    """
    if not settings.site_engine_enabled or task.site_link_url:
        return None
    root = settings.site_configs_dir or settings.worker_root_dir / "site_configs"
    return find_site_config(root, task.script_folder, task.script_name)


ENGINE_BROWSER_LANGUAGE = "en-US"


def new_engine_driver():
    """Chrome for the site engine, through the compat factory (tracked, headless setting, cleanup).

    The language is fixed to en-US: some sites format dates by browser language (equipnet shows
    14/01/2027 to an en-GB browser and 1/14/2027 to en-US), so every machine reads the same thing.
    Old scripts keep their own Chrome settings.
    """
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    options = Options()
    options.add_argument(f"--lang={ENGINE_BROWSER_LANGUAGE}")
    options.add_experimental_option("prefs", {"intl.accept_languages": ENGINE_BROWSER_LANGUAGE})
    return webdriver.Chrome(options=options)


def run_site_engine(
    config: "SiteConfig",
    task: ScrapeUnitTask,
    neg_pos_rules: dict[str, tuple[list[str], list[str]]],
    heartbeat_fn: Callable[[str], None] | None = None,
) -> tuple[int, pd.DataFrame]:
    """Run the site engine with the worker's services; same return shape as a legacy script."""
    services = EngineServices(
        new_driver=new_engine_driver,
        prefilter=lambda df, cols, kw: worker_filters.filterdataframe(df, cols, kw, neg_pos_rules),
        is_seen=lambda url: worker_filters.uniqueLotNo(url) == "Available",
        save_image=worker_filters.saveImageInFolder,
        pulse=heartbeat_fn,
        # On a failure Chrome stays open: driver_execution_scope saves the page (failure capture),
        # then closes every Chrome it tracks.
        quit_on_error=False,
    )
    result = SiteRunner(config, services, site_name=task.site_name).run(task.keyword)
    return result.raw_count, result.frame


def execute_scrape_unit_with_adapter(
    task: ScrapeUnitTask,
    settings: WorkerSettings,
    ingest_client: IngestClient,
    heartbeat_fn: Callable[[str], None] | None = None,
) -> ScrapeExecutionStats:
    """Run one ScrapeUnitTask (site engine or legacy script) and flush results to Master API."""
    install_runtime_shims(settings)
    engine_config = site_engine_config(task, settings)
    fn = None
    if engine_config is None:
        folder = settings.worker_root_dir / task.script_folder
        _mod, fn = load_scraper_callable(folder, task.script_name)

    rules = task.filter_rules or FilterRuleSet()
    flusher = BatchFlusher(
        client=ingest_client,
        run_id=task.run_id,
        pipeline=task.pipeline,
        site_id=task.site_id,
        site_name=task.site_name,
        keyword=task.keyword,
        batch_size=settings.ingest_batch_size,
        flush_interval_sec=float(settings.ingest_flush_interval_sec),
        on_flush=(lambda resp: heartbeat_fn(f"flushed_batch:{resp.batch_seq}")) if heartbeat_fn else None,
    )

    capture = make_failure_capture(settings, task.site_name, task.keyword)
    with driver_execution_scope(heartbeat_fn=heartbeat_fn, failure_capture=capture) as driver_state:
        with worker_filters.filter_runtime_scope(url_checker=ingest_client):
            if engine_config is not None:
                raw_count, raw_df = run_site_engine(engine_config, task, rules.negative_positive, heartbeat_fn)
            else:
                raw_count, raw_df = invoke_scraper_callable(fn, task, rules.negative_positive)
            filtered_df = apply_post_scrape_filters(raw_df, task)
            if not filtered_df.empty:
                flusher.add_dataframe(filtered_df, raw_total_for_unit=raw_count)
            else:
                flusher.close()

        return ScrapeExecutionStats(
            raw_count=raw_count,
            filtered_count=len(filtered_df),
            inserted_count=flusher.total_upserted,
            batches_sent=flusher.batches_sent,
            last_url=driver_state.last_url,
        )
