# Auction Worker (`auction-worker`)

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
