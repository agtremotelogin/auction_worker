"""Scraper health check for the keyword or All Data pipeline, in resumable time-boxed chunks.

Runs each site's scraper (keyword: with one test keyword) and records whether it works.
Nothing is sent to the Master API or the database: results go to a CSV file only.

1. On the master:  python health_export.py [--pipeline alldata]   (writes health_check/<pipeline>_sites.json)
2. On the worker:  python health_check.py [--pipeline alldata]    (runs ~10 minutes, then stops)
   Run it again to continue with the next sites. Already-checked sites are skipped.

Options:
  --pipeline keyword    keyword (default) or alldata
  --minutes 10          time budget for this chunk (no new site starts after the budget
                        minus --site-timeout, so a chunk ends within about --minutes)
  --parallel 2          Chromes at the same time
  --site-timeout 240    seconds before one site is stopped and marked "timeout"
  --only 1,3,5          check only these site IDs (also re-checks them)
  --retry               re-check sites whose last result was not "ok"
  --recheck-all         re-check every site (fresh status for all)
  --fallback-keyword X  test sites with no linked keyword using X (default: skip them)
  --summary             print the summary of all results so far and exit

Files: health_check/<pipeline>_results.csv keeps every check (history);
       health_check/<pipeline>_latest.csv has one row per site (latest check) with a works_now column.

Statuses:
  ok              rows left after the keyword filters (data would be saved)
  filtered_out    the site returned rows, but the filterKeywords rules removed all of them
  zero_suspicious 0 rows, but this keyword returned rows in past runs (script may be broken silently)
  zero            0 rows and no past results for this keyword
  error           scraper raised an error (see error_type / error)
  timeout_working stopped after --site-timeout seconds, but the script was finding lots
                  (lots_seen > 0: probably works, just slow; the URL check treats every lot as new)
  timeout         stopped after --site-timeout seconds without finding any lot
  no_keyword      site has no keyword linked in KeyWords (the pipeline never scrapes it)
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITES_DIR = ROOT.parent / "auction-master" / "health_check"
RESULTS_DIR = ROOT / "health_check"
RESULT_MARK = "HEALTH_RESULT:"
PROGRESS_MARK = "HEALTH_PROGRESS:"
FIELDS = [
    "checked_at", "site_id", "site_name", "script_name", "keyword", "status",
    "raw_count", "filtered_count", "seconds", "error_type", "error", "last_url",
    "hist_keyword_rows", "hist_site_rows", "hist_last_run", "lots_seen",
]


# --------------------------------------------------------------------------- child: one site
def run_one(site: dict, filter_rules: dict, pipeline: str) -> dict:
    """Run one scraper in this process (called in a child process) and return the result."""
    import traceback

    from worker_core.config import get_worker_settings
    from worker_core.contracts import CONTRACT_VERSION, FilterRuleSet, IngestBatchResponse, ScrapeUnitTask
    from worker_core.scraper_adapter import execute_scrape_unit_with_adapter, install_runtime_shims

    class DryRunIngest:
        """Stands in for the Master API: counts rows, saves nothing, treats every URL as new."""

        def __init__(self) -> None:
            self.rows = 0
            self.lots_seen = 0

        def send_batch(self, req):  # noqa: ANN001
            self.rows += len(req.lots)
            return IngestBatchResponse(req.run_id, req.batch_seq, len(req.lots), len(req.lots))

        def check_url_exists(self, url: str) -> bool:  # noqa: ARG002
            # Called once per lot by legacy `uniqueLotNo`: report progress so a timed-out
            # site still shows whether it was finding lots.
            self.lots_seen += 1
            print(f"{PROGRESS_MARK}{self.lots_seen}", flush=True)
            return False

        def check_urls_exist(self, urls):  # noqa: ANN001
            return {u: False for u in urls}

    settings = get_worker_settings()
    install_runtime_shims(settings)
    rules = FilterRuleSet(
        negative_positive={k: (v[0], v[1]) for k, v in filter_rules.get("negative_positive", {}).items()},
        mandatory=filter_rules.get("mandatory", {}),
    )
    task = ScrapeUnitTask(
        contract_version=CONTRACT_VERSION,
        run_id=f"health-{site['site_id']}",
        pipeline=pipeline,
        site_id=site["site_id"],
        site_name=site["site_name"],
        site_category=site.get("site_category"),
        script_folder="AllDataScript" if pipeline == "alldata" else "Scripts",
        script_name=site["script_name"],
        keyword=site.get("keyword"),
        filter_rules=rules,
    )
    last_url = {"url": ""}

    def heartbeat(detail: str) -> None:
        if detail.startswith("nav:"):
            last_url["url"] = detail[4:]

    out = {"raw_count": 0, "filtered_count": 0, "error_type": "", "error": "", "last_url": ""}
    ingest = DryRunIngest()
    try:
        stats = execute_scrape_unit_with_adapter(task, settings, ingest, heartbeat_fn=heartbeat)
        out.update(raw_count=stats.raw_count, filtered_count=stats.filtered_count)
    except Exception as exc:  # noqa: BLE001 - record any scraper failure
        out.update(error_type=type(exc).__name__, error=str(exc).splitlines()[0][:300] if str(exc) else "")
        traceback.print_exc()
    out["last_url"] = last_url["url"]
    out["lots_seen"] = ingest.lots_seen
    return out


# --------------------------------------------------------------------------- parent: scheduling
def _kill_tree(proc: subprocess.Popen) -> None:
    """Stop the child and every Chrome/chromedriver it started."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _check_site(site: dict, sites_file: Path, timeout: int, pipeline: str) -> dict:
    payload = base64.b64encode(json.dumps(site).encode()).decode()
    cmd = [sys.executable, str(Path(__file__).resolve()), "--run-one", payload, "--sites", str(sites_file),
           "--pipeline", pipeline]
    started = time.monotonic()
    kwargs = {"start_new_session": True} if os.name != "nt" else {}
    proc = subprocess.Popen(
        cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding="utf-8", errors="replace", **kwargs,
    )
    try:
        output, _ = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        output, _ = proc.communicate()
        timed_out = True
    seconds = round(time.monotonic() - started)

    result = {"raw_count": 0, "filtered_count": 0, "error_type": "", "error": "", "last_url": "", "lots_seen": 0}
    progress = [ln for ln in (output or "").splitlines() if ln.startswith(PROGRESS_MARK)]
    if progress:
        result["lots_seen"] = int(progress[-1][len(PROGRESS_MARK):])
    for line in reversed((output or "").splitlines()):
        if line.startswith(RESULT_MARK):
            result.update(json.loads(line[len(RESULT_MARK):]))
            break
    else:
        if not timed_out:
            tail = [ln for ln in (output or "").splitlines() if ln.strip()][-1:] or ["no output"]
            result.update(error_type="ChildCrashed", error=tail[0][:300])

    if timed_out:
        status = "timeout_working" if result["lots_seen"] > 0 else "timeout"
    elif result["error_type"]:
        status = "error"
    elif result["filtered_count"] > 0:
        status = "ok"
    elif result["raw_count"] > 0:
        status = "filtered_out"
    elif site.get("hist_keyword_rows", 0) > 0 or site.get("hist_keyword_raw", 0) > 0:
        status = "zero_suspicious"
    else:
        status = "zero"
    return {**result, "status": status, "seconds": seconds}


def _load_results(path: Path) -> dict[int, dict]:
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8", newline="") as f:
        return {int(r["site_id"]): r for r in csv.DictReader(f)}  # last row per site wins


def _append_result(path: Path, row: dict, lock: threading.Lock) -> None:
    with lock:
        new_file = not path.is_file()
        fields = FIELDS
        if not new_file:  # keep the existing file's columns (older files lack newer columns)
            with path.open(encoding="utf-8", newline="") as f:
                fields = next(csv.reader(f), FIELDS) or FIELDS
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            f = path.open("a", encoding="utf-8", newline="")
        except PermissionError:  # file open in Excel etc.: don't crash, save beside it
            path = path.with_name(path.stem + "_locked_fallback.csv")
            new_file = not path.is_file()
            fields = FIELDS
            print(f"  WARNING: results file is locked; saving to {path}", flush=True)
            f = path.open("a", encoding="utf-8", newline="")
        with f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            if new_file:
                w.writeheader()
            w.writerow(row)


def _print_summary(results: dict[int, dict], total: int) -> None:
    for r in results.values():  # results saved before "filtered_out" existed
        if r["status"] == "ok" and str(r.get("filtered_count")) == "0":
            r["status"] = "filtered_out"
    counts: dict[str, int] = {}
    for r in results.values():
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    print(f"\n=== Checked {len(results)} of {total} sites ===")
    for status in ("ok", "filtered_out", "timeout_working", "zero_suspicious", "zero", "error", "timeout",
                   "no_keyword"):
        if counts.get(status):
            print(f"  {status:16} {counts[status]}")
    bad = [r for r in results.values() if r["status"] in ("error", "timeout", "zero_suspicious", "filtered_out")]
    if bad:
        print("\nNeeds attention (most past data first):")
        for r in sorted(bad, key=lambda r: -int(r.get("hist_site_rows") or 0)):
            print(f"  {r['site_id']:>5} {r['site_name']:24} {r['status']:16} "
                  f"past_rows={r.get('hist_site_rows')}  {r.get('error_type','')}: {r.get('error','')[:90]}")


WORKS_NOW = {  # status -> simple answer for <pipeline>_latest.csv
    "ok": "yes", "filtered_out": "yes", "timeout_working": "probably (slow)",
    "zero": "unknown (0 rows)", "zero_suspicious": "no", "error": "no", "timeout": "no",
    "no_keyword": "not scraped (no keyword)",
}
LATEST_FIELDS = [
    "works_now", "site_id", "site_name", "status", "raw_count", "filtered_count", "lots_seen",
    "error_type", "error", "keyword", "script_name", "hist_site_rows", "hist_last_run", "checked_at",
]


def _write_latest(results_path: Path, results: dict[int, dict], sites: list[dict]) -> None:
    """One row per site (latest check), best first, so it is easy to see which sites work now."""
    order = list(WORKS_NOW.values())
    names = {s["site_id"]: s for s in sites}
    rows = []
    for sid in names:
        r = results.get(sid)
        if r is None:
            rows.append({"works_now": "not checked yet", "site_id": sid, "site_name": names[sid]["site_name"],
                         "script_name": names[sid]["script_name"]})
            continue
        rows.append({**r, "works_now": WORKS_NOW.get(r["status"], r["status"]), "error": (r.get("error") or "")[:200]})
    rows.sort(key=lambda r: (order.index(r["works_now"]) if r["works_now"] in order else len(order),
                             -int(r.get("hist_site_rows") or 0)))
    path = results_path.with_name(results_path.stem.replace("_results", "") + "_latest.csv")
    try:
        with path.open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=LATEST_FIELDS, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        print(f"\nOne row per site: {path}")
    except PermissionError:
        print(f"\nWARNING: {path} is open in another app; close it and run with --summary to rewrite it.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scraper health check (dry run, chunked).")
    parser.add_argument("--pipeline", choices=("keyword", "alldata"), default="keyword")
    parser.add_argument("--sites", type=Path, default=None)
    parser.add_argument("--results", type=Path, default=None)
    parser.add_argument("--minutes", type=float, default=10)
    parser.add_argument("--parallel", type=int, default=2)
    parser.add_argument("--site-timeout", type=int, default=240)
    parser.add_argument("--only", type=str, default=None)
    parser.add_argument("--retry", action="store_true")
    parser.add_argument("--recheck-all", action="store_true")
    parser.add_argument("--fallback-keyword", type=str, default=None)
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--run-one", type=str, default=None, help=argparse.SUPPRESS)
    args = parser.parse_args()
    args.sites = args.sites or SITES_DIR / f"{args.pipeline}_sites.json"
    args.results = args.results or RESULTS_DIR / f"{args.pipeline}_results.csv"

    data = json.loads(args.sites.read_text(encoding="utf-8"))

    if args.run_one:  # child process
        site = json.loads(base64.b64decode(args.run_one))
        print(RESULT_MARK + json.dumps(run_one(site, data["filter_rules"], args.pipeline)), flush=True)
        return

    sites = data["sites"]
    results = _load_results(args.results)
    if args.summary:
        _print_summary(results, len(sites))
        _write_latest(args.results, results, sites)
        return

    only = {int(x) for x in args.only.split(",")} if args.only else None
    todo = []
    for s in sites:
        if only is not None:
            if s["site_id"] in only:
                todo.append(s)
            continue
        prev = results.get(s["site_id"])
        if prev is None or args.recheck_all or (args.retry and prev["status"] != "ok"):
            todo.append(s)

    lock = threading.Lock()
    budget = args.minutes * 60
    start = time.monotonic()
    print(f"{len(todo)} sites to check; budget {args.minutes:g} min, {args.parallel} at a time, "
          f"{args.site_timeout}s per site. Results: {args.results}")

    def worker(site: dict) -> None:
        if time.monotonic() - start + args.site_timeout > budget:
            return  # out of time for this chunk; picked up by the next run
        base = {
            "checked_at": datetime.now().isoformat(timespec="seconds"),
            "site_id": site["site_id"], "site_name": site["site_name"], "script_name": site["script_name"],
            "hist_keyword_rows": site.get("hist_keyword_rows", 0), "hist_site_rows": site.get("hist_site_rows", 0),
            "hist_last_run": site.get("hist_last_run") or "",
        }
        keyword = site.get("keyword") or args.fallback_keyword
        if args.pipeline == "keyword" and not keyword:
            row = {**base, "keyword": "", "status": "no_keyword", "seconds": 0}
        else:
            print(f"  start  {site['site_id']:>5} {site['site_name']} ({keyword or 'all data'})", flush=True)
            res = _check_site({**site, "keyword": keyword}, args.sites, args.site_timeout, args.pipeline)
            row = {**base, "keyword": keyword or "", **res}
        _append_result(args.results, row, lock)
        results[site["site_id"]] = {k: str(v) for k, v in row.items()}
        print(f"  {row['status']:16}{site['site_id']:>5} {site['site_name']:24} raw={row.get('raw_count', '')} "
              f"lots_seen={row.get('lots_seen', '')} {row.get('seconds', 0)}s {row.get('error_type', '')}", flush=True)

    with ThreadPoolExecutor(max_workers=max(1, args.parallel)) as pool:
        list(pool.map(worker, todo))

    left = sum(1 for s in sites if s["site_id"] not in results)
    _print_summary(results, len(sites))
    _write_latest(args.results, results, sites)
    print(f"\nThis chunk took {round((time.monotonic() - start) / 60, 1)} min. "
          + (f"{left} sites left: run `python health_check.py --pipeline {args.pipeline}` again."
             if left else "All sites checked."))


if __name__ == "__main__":
    main()
