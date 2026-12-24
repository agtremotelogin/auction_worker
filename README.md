# Auction Worker (`auction-worker`)

> **Deploying on Ubuntu servers:** see [DEPLOY.md](../DEPLOY.md) (Python 3.14, Chrome + Xvfb, systemd, cron, firewall).

Stateless scraping worker repository for Windows VMs (**Temporal Cloud + Selenium 4 + Master FastAPI Data Plane**).

> **Zero DB Access:** This repo contains zero DB files (`schema.sql`, `db.py`), zero DB drivers (`psycopg`, `sqlalchemy`), and zero DB credentials. It is safe to deploy via `git clone` / `git pull` onto any number of horizontal Windows Worker VMs.

## Setup on a Windows Worker VM
1. Clone and enter the repo:
   ```powershell
   git clone <your-worker-repo-url> auction-worker
   cd auction-worker
   ```
2. Create a virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and set:
   * `TEMPORAL_ADDRESS`, `TEMPORAL_NAMESPACE`, `TEMPORAL_API_KEY`
   * `MASTER_API_URL` (e.g. `http://<master-server-ip>:8000`)
   * `WORKER_MAX_CONCURRENT_ACTIVITIES` (recommended `2`–`4` Chrome windows per VM)

## Starting Workers (Strict Pipeline Isolation)
Each worker entrypoint binds strictly to one pipeline queue and rejects mismatched tasks:
```powershell
python worker_keyword.py   # polls worker-keyword (Scripts/)
python worker_alldata.py   # polls worker-alldata (AllDataScript/)
python worker_cloud.py     # polls worker-cloud   (Scripts/)
```

To scale horizontally, deploy more Windows VMs running the desired `worker_*.py` entrypoint against the same Temporal Cloud namespace.

## Local Worker Logs

Each worker writes to the console and to a local rotating log file on that VM. By default, files are stored in `logs/` under the worker repository, one file per running worker:

* `logs/worker-keyword-1.log`, `logs/worker-keyword-2.log`, ... (1 = first keyword worker running, 2 = second, ...)
* `logs/worker-alldata-1.log`, ...
* `logs/worker-cloud-1.log`, ...

The number is picked automatically (a small `.lock` file per number): start 3 workers with the same command and they write to `-1`, `-2` and `-3`. A stopped worker frees its number and the next one started reuses it. The first log line says which file a worker uses.

Set `WORKER_LOG_DIR` to use another local folder. Each file rotates at 10 MiB by default and keeps 10 backups (`.log.1`, `.log.2`, and so on). Configure the limit with `WORKER_LOG_MAX_BYTES` and `WORKER_LOG_BACKUP_COUNT`. The `logs/` directory is excluded from Git. Worker-added records include activity lifecycle, run/site/keyword/attempt context, scrape counts, and exception tracebacks; they do not intentionally include lot payloads or credential values. Legacy scraper modules may emit their own messages, so review any custom scraper logging before handling the files as sensitive operational data.

With the defaults, each pipeline uses about 110 MiB at most for its active log and backups. Logs are local to the VM, so copy them from that machine when investigating an issue.

## Universal `BatchFlusher` Behavior
Workers flush scraped lots to `MASTER_API_URL/api/v1/ingest/batch` (gzipped) whenever **any** threshold is reached:
1. `500` rows buffered (`INGEST_BATCH_SIZE`), **or**
2. `5 minutes` elapsed since last flush (`INGEST_FLUSH_INTERVAL_SEC`), **or**
3. End of the scrape task.

## Running Tests
```powershell
$env:PYTHONPATH = "."
pytest tests -v
```
