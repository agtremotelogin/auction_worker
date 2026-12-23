"""Developer commands for site settings. Run from the auction-worker folder:

  python -m site_engine check
      Validate every settings file (fast, no browser). Run before committing.

  python -m site_engine try keyword/wisconsinsurplus --keyword Truck [--pages 1] [--details 3]
      Run one site in Chrome (nothing is saved to the DB) and print what it found.
      The full table is written to logs/site_engine/<site>_<keyword>.csv.

  python -m site_engine compare keyword/wisconsinsurplus --keyword Truck [--pages 1] [--details 3]
      Run the legacy script AND the settings on the same keyword and show the differences.

Chrome follows HEADLESS in .env; add --headless to hide it for one run.
"""

from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
from pathlib import Path

import pandas as pd

from site_engine import ConfigError, EngineServices, SiteRunner, all_config_paths, load_site_config
from site_engine.registry import FOLDERS

WORKER_ROOT = Path(__file__).resolve().parent.parent
CONFIG_ROOT = WORKER_ROOT / "site_configs"
OUT_DIR = WORKER_ROOT / "logs" / "site_engine"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m site_engine", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="validate all settings files")
    for name in ("try", "compare"):
        p = sub.add_parser(name)
        p.add_argument("site", help="e.g. keyword/wisconsinsurplus")
        p.add_argument("--keyword", default="", help="search term (keyword pipeline)")
        p.add_argument("--pages", type=int, default=None, help="read at most N result pages")
        p.add_argument("--details", type=int, default=None, help="open at most N detail pages")
        p.add_argument("--headless", action="store_true", help="hide Chrome for this run")
        p.add_argument("--images", action="store_true", help="also download images (off by default)")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    if args.cmd == "check":
        return _check()
    return _run(args, compare=args.cmd == "compare")


# ---- check ----------------------------------------------------------------------------------

def _check() -> int:
    paths = all_config_paths(CONFIG_ROOT)
    bad = 0
    for pipeline, path in paths:
        try:
            cfg = load_site_config(path, pipeline, root=CONFIG_ROOT)
            state = "" if cfg.enabled else "  (disabled: legacy script is used)"
            print(f"OK    {pipeline}/{path.stem}{state}")
        except ConfigError as exc:
            bad += 1
            print(f"ERROR {exc}")
    print(f"\n{len(paths) - bad} OK, {bad} with errors")
    return 1 if bad else 0


# ---- try / compare --------------------------------------------------------------------------

def _run(args: argparse.Namespace, compare: bool) -> int:
    from worker_core.config import get_worker_settings
    from worker_core.driver_compat import driver_execution_scope
    from worker_core import worker_filters
    from worker_core.scraper_adapter import install_runtime_shims, new_engine_driver

    pipeline, _, stem = args.site.partition("/")
    if pipeline not in FOLDERS.values() or not stem:
        print("site must look like keyword/<name> or alldata/<name>")
        return 2
    config = load_site_config(CONFIG_ROOT / pipeline / f"{stem}.toml", pipeline, root=CONFIG_ROOT)
    if args.pages:
        config = dataclasses.replace(config, paging=dataclasses.replace(config.paging, max_pages=args.pages))

    settings = get_worker_settings()
    if args.headless:
        settings.headless = True
    install_runtime_shims(settings)

    services = EngineServices(
        new_driver=new_engine_driver,  # same Chrome as the worker (en-US)
        prefilter=lambda df, cols, kw: worker_filters.filterdataframe(df, cols, kw, {}),
        is_seen=None,  # dev runs never look at the DB
        save_image=worker_filters.saveImageInFolder if args.images else None,
    )
    with driver_execution_scope():
        result = SiteRunner(config, services, site_name=stem, detail_limit=args.details).run(args.keyword)
    _show(result.frame, f"settings ({result.stats.summary()})")
    out = _save(result.frame, stem, args.keyword)
    print(f"\nfull table: {out}")
    if not compare:
        return 0

    legacy = _run_legacy(settings, pipeline, stem, args.keyword)
    _show(legacy, "legacy script")
    _diff(legacy, result.frame)
    return 0


def _run_legacy(settings, pipeline: str, stem: str, keyword: str) -> pd.DataFrame:
    from worker_core.driver_compat import driver_execution_scope
    from worker_core.scraper_adapter import invoke_scraper_callable, load_scraper_callable
    from worker_core.contracts import CONTRACT_VERSION, ScrapeUnitTask

    folder = {v: k for k, v in FOLDERS.items()}[pipeline]
    _mod, fn = load_scraper_callable(settings.worker_root_dir / folder, stem)
    task = ScrapeUnitTask(contract_version=CONTRACT_VERSION, run_id="dev", pipeline=pipeline, site_id=0, site_name=stem,
                          site_category=None, script_folder=folder, script_name=stem, keyword=keyword or None)
    print("\nrunning the legacy script ...")
    try:
        with driver_execution_scope():
            raw, df = invoke_scraper_callable(fn, task, {})
        print(f"legacy read {raw} rows before its filter")
    except Exception as exc:  # noqa: BLE001 - show it, the comparison is still useful
        print(f"legacy script failed: {type(exc).__name__}: {str(exc).splitlines()[0][:200]}")
        return pd.DataFrame()
    return df


def _show(frame: pd.DataFrame, title: str, rows: int = 8) -> None:
    print(f"\n=== {title}: {len(frame)} rows")
    if frame.empty:
        return
    shown = frame.head(rows).drop(columns=["imageName"], errors="ignore")
    print(shown.to_string(index=False, max_colwidth=32))


def _diff(legacy: pd.DataFrame, new: pd.DataFrame) -> None:
    print("\n=== comparison (matched on URL)")
    if legacy.empty or "URL" not in legacy.columns:
        print("legacy returned nothing to compare")
        return
    old_urls, new_urls = set(legacy["URL"].astype(str)), set(new["URL"].astype(str))
    print(f"legacy {len(old_urls)} | settings {len(new_urls)} | both {len(old_urls & new_urls)}"
          f" | only legacy {len(old_urls - new_urls)} | only settings {len(new_urls - old_urls)}")
    common = old_urls & new_urls
    if not common:
        return
    a = legacy.drop_duplicates("URL").set_index("URL")
    b = new.drop_duplicates("URL").set_index("URL")
    for col in [c for c in b.columns if c in a.columns and c != "imageName"]:
        same = sum(str(a.at[u, col]).strip() == str(b.at[u, col]).strip() for u in common)
        line = f"  {col:13} same in {same}/{len(common)}"
        if same < len(common):
            u = next(u for u in common if str(a.at[u, col]).strip() != str(b.at[u, col]).strip())
            line += f"   e.g. legacy={str(a.at[u, col])[:45]!r} settings={str(b.at[u, col])[:45]!r}"
        print(line)


def _save(frame: pd.DataFrame, stem: str, keyword: str) -> Path:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    safe_kw = "".join(c if c.isalnum() else "_" for c in keyword) or "all"
    path = OUT_DIR / f"{stem}_{safe_kw}.csv"
    frame.to_csv(path, index=False)
    return path


if __name__ == "__main__":
    sys.exit(main())
