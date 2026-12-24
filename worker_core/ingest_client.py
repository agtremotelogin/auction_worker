"""Worker HTTP Data-Plane client and universal BatchFlusher (zero DB dependencies)."""

from __future__ import annotations

import dataclasses
import gzip
import json
import logging
import time
from typing import Any, Callable, Iterable

import httpx

from worker_core import images
from worker_core.contracts import (
    CONTRACT_VERSION,
    CheckUrlsRequest,
    CheckUrlsResponse,
    IngestBatchRequest,
    IngestBatchResponse,
    LotRecord,
    PipelineKind,
)

_RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
logger = logging.getLogger(__name__)


class IngestClientError(RuntimeError):
    """Raised when Master Data-Plane HTTP communication fails permanently."""


class IngestClient:
    """HTTP client sending gzipped lot batches and URL checks to Master Data-Plane API."""

    def __init__(
        self,
        base_url: str,
        client: httpx.Client | None = None,
        max_retries: int = 3,
        backoff_base_sec: float = 0.5,
        timeout_sec: float = 30.0,
        sleep_fn: Callable[[float], None] = time.sleep,
        retry_for_sec: float = 0.0,
        max_backoff_sec: float = 30.0,
        on_wait: Callable[[str], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """`max_retries` retries at least; with `retry_for_sec` > 0 it keeps retrying until that many
        seconds have passed since the first failure (an API or DB restart is ridden out instead of
        failing a job whose scraping is already done). Waits double up to `max_backoff_sec`.
        `on_wait` runs before each wait (the worker passes its heartbeat: Temporal sees the job is
        alive, and a cancel still stops it).
        """
        self.base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout_sec)
        self.max_retries = max_retries
        self.backoff_base_sec = backoff_base_sec
        self.retry_for_sec = max(0.0, retry_for_sec)
        self.max_backoff_sec = max_backoff_sec
        self._sleep = sleep_fn
        self._on_wait = on_wait
        self._clock = clock
        self._url_cache: dict[str, bool] = {}

    def __enter__(self) -> IngestClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def _post_gzip_json(self, path: str, payload_obj: Any) -> dict[str, Any]:
        """POST a gzipped JSON dataclass payload with exponential backoff on transient errors."""
        raw_json = json.dumps(dataclasses.asdict(payload_obj), ensure_ascii=False).encode("utf-8")
        compressed = gzip.compress(raw_json)
        headers = {
            "Content-Type": "application/json",
            "Content-Encoding": "gzip",
            # TODO: Add Authorization: Bearer <token> header when Master API auth is enabled.
        }

        last_exc: Exception | None = None
        first_failure: float | None = None
        attempt = 0
        while True:
            try:
                resp = self._client.post(path, content=compressed, headers=headers)
                if resp.status_code in _RETRYABLE_STATUS_CODES:
                    raise IngestClientError(
                        f"Master API {path} returned retryable status {resp.status_code}"
                    )
                if resp.status_code >= 400:
                    raise IngestClientError(
                        f"Master API {path} rejected payload ({resp.status_code})"
                    )
                return resp.json()
            except (httpx.RequestError, IngestClientError) as exc:
                # Non-retryable 4xx errors raise immediately.
                if isinstance(exc, IngestClientError) and "rejected payload" in str(exc):
                    raise
                last_exc = exc
                now = self._clock()
                first_failure = now if first_failure is None else first_failure
                waited = now - first_failure
                delay = min(self.max_backoff_sec, self.backoff_base_sec * (2**attempt))
                if attempt >= self.max_retries and waited + delay > self.retry_for_sec:
                    break
                logger.warning(
                    "Transient Master API failure | endpoint=%s attempt=%d error_type=%s retry_in=%.1fs "
                    "failing_for=%.0fs/%.0fs",
                    path,
                    attempt + 1,
                    type(exc).__name__,
                    delay,
                    waited,
                    self.retry_for_sec,
                )
                if self._on_wait is not None:
                    self._on_wait(f"api_retry:{path}")
                self._sleep(delay)
                attempt += 1

        failing_for = self._clock() - first_failure if first_failure is not None else 0.0
        raise IngestClientError(
            f"Failed calling {path} after {attempt + 1} attempts ({failing_for:.0f}s): {last_exc}"
        ) from last_exc

    def send_batch(self, req: IngestBatchRequest) -> IngestBatchResponse:
        """Send one batch of normalized lots to `POST /api/v1/ingest/batch`."""
        data = self._post_gzip_json("/api/v1/ingest/batch", req)
        return IngestBatchResponse(
            run_id=str(data["run_id"]),
            batch_seq=int(data["batch_seq"]),
            received_count=int(data["received_count"]),
            upserted_count=int(data["upserted_count"]),
            inserted_images={str(k): int(v) for k, v in (data.get("inserted_images") or {}).items()},
        )

    def check_urls_exist(self, urls: Iterable[str], chunk_size: int = 500) -> dict[str, bool]:
        """Check URL existence against Master API with in-memory per-client caching."""
        normalized = [u.strip() for u in urls if u and u.strip()]
        uncached = [u for u in dict.fromkeys(normalized) if u not in self._url_cache]

        for i in range(0, len(uncached), chunk_size):
            chunk = uncached[i : i + chunk_size]
            data = self._post_gzip_json("/api/v1/lots/check-urls", CheckUrlsRequest(urls=chunk))
            parsed = CheckUrlsResponse(existing=dict(data.get("existing", {})))
            for url in chunk:
                self._url_cache[url] = bool(parsed.existing.get(url, False))

        return {u: self._url_cache.get(u, False) for u in normalized}

    def check_url_exists(self, url: str) -> bool:
        """Check whether a single URL already exists in Master's `extracteddata`."""
        clean = (url or "").strip()
        if not clean:
            return False
        return self.check_urls_exist([clean]).get(clean, False)


def _clean_cell(val: Any) -> str:
    """Safely convert pandas/dict values (including NaN/None) to clean strings."""
    if val is None:
        return ""
    if isinstance(val, float) and val != val:  # NaN check without requiring pandas/math import
        return ""
    text = str(val).strip()
    return "" if text.lower() == "nan" else text


def row_dict_to_lot_record(row: dict[str, Any], fallback_keyword: str | None = None) -> LotRecord:
    """Convert a legacy scraper DataFrame row dict into a normalized LotRecord."""
    return LotRecord(
        lot_no=_clean_cell(row.get("Lot_No")),
        item_name=_clean_cell(row.get("Item_Name")),
        description=_clean_cell(row.get("Description")),
        location=_clean_cell(row.get("Location")),
        auction_type=_clean_cell(row.get("Auction_Type")),
        auction_date=_clean_cell(row.get("AuctionDate")),
        auctioneer=_clean_cell(row.get("Auctioneer")),
        url=_clean_cell(row.get("URL")),
        img_url=_clean_cell(row.get("Img_URL")),
        search_item_in_quote=fallback_keyword,
        image_name=_clean_cell(row.get("imageName")),
    )


class BatchFlusher:
    """Universal flusher: sends chunks on `batch_size` rows OR `flush_interval_sec` OR `End of Task`."""

    def __init__(
        self,
        client: IngestClient,
        run_id: str,
        pipeline: PipelineKind,
        site_id: int,
        site_name: str,
        keyword: str | None = None,
        batch_size: int = 500,
        flush_interval_sec: float = 300.0,
        clock: Callable[[], float] = time.monotonic,
        on_flush: Callable[[IngestBatchResponse], None] | None = None,
    ) -> None:
        self.client = client
        self.run_id = run_id
        self.pipeline = pipeline
        self.site_id = site_id
        self.site_name = site_name
        self.keyword = keyword
        self.batch_size = max(1, batch_size)
        self.flush_interval_sec = max(1.0, flush_interval_sec)
        self._clock = clock
        self._on_flush = on_flush

        self._buffer: list[LotRecord] = []
        self._last_flush_ts: float = self._clock()
        self.batch_seq: int = 0
        self.batches_sent: int = 0
        self.total_received: int = 0
        self.total_upserted: int = 0
        self.raw_total_for_unit: int = 0

    def add(self, lot: LotRecord, raw_total_for_unit: int | None = None) -> None:
        """Buffer a single LotRecord and flush if row or elapsed-time threshold is reached."""
        if raw_total_for_unit is not None:
            self.raw_total_for_unit = max(self.raw_total_for_unit, raw_total_for_unit)
        self._buffer.append(lot)

        elapsed = self._clock() - self._last_flush_ts
        if len(self._buffer) >= self.batch_size or elapsed >= self.flush_interval_sec:
            self.flush(is_final=False)

    def add_rows(self, rows: Iterable[dict[str, Any]], raw_total_for_unit: int | None = None) -> None:
        """Buffer row dicts from a scraper and flush incrementally per universal thresholds."""
        for row in rows:
            self.add(
                row_dict_to_lot_record(row, fallback_keyword=self.keyword),
                raw_total_for_unit=raw_total_for_unit,
            )

    def add_dataframe(self, df: Any, raw_total_for_unit: int | None = None) -> None:
        """Stream all rows of a pandas DataFrame through `BatchFlusher` and flush on completion."""
        if df is None or len(df) == 0:
            return
        records = df.to_dict(orient="records")
        total = raw_total_for_unit if raw_total_for_unit is not None else len(records)
        self.add_rows(records, raw_total_for_unit=total)
        self.flush(is_final=True)

    def flush(self, is_final: bool = False) -> list[IngestBatchResponse]:
        """Flush buffered rows in `batch_size` chunks to Master Data-Plane API."""
        responses: list[IngestBatchResponse] = []
        if not self._buffer:
            return responses

        while self._buffer:
            chunk = self._buffer[: self.batch_size]
            del self._buffer[: self.batch_size]
            self.batch_seq += 1
            chunk_is_final = is_final and not self._buffer

            req = IngestBatchRequest(
                contract_version=CONTRACT_VERSION,
                run_id=self.run_id,
                pipeline=self.pipeline,
                site_id=self.site_id,
                site_name=self.site_name,
                keyword=self.keyword,
                batch_seq=self.batch_seq,
                is_final_batch=chunk_is_final,
                raw_total_for_unit=self.raw_total_for_unit,
                lots=chunk,
            )
            resp = self.client.send_batch(req)
            self.batches_sent += 1
            self.total_received += resp.received_count
            self.total_upserted += resp.upserted_count
            logger.info(
                "Ingest batch acknowledged | batch_seq=%d received=%d upserted=%d final=%s",
                resp.batch_seq,
                resp.received_count,
                resp.upserted_count,
                chunk_is_final,
            )
            responses.append(resp)
            # Like the legacy master: a newly inserted lot's image becomes processed/<Lot_Id>.jpg.
            for image_name, lot_id in resp.inserted_images.items():
                images.move_image_to_processed(image_name, lot_id)
            if self._on_flush is not None:
                self._on_flush(resp)

        self._last_flush_ts = self._clock()
        return responses

    def close(self) -> list[IngestBatchResponse]:
        """Final End-of-Task flush."""
        return self.flush(is_final=True)
