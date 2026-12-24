"""Tests for Chunk 4: IngestClient and universal BatchFlusher."""

from __future__ import annotations

import gzip
import json

import httpx
import pandas as pd
import pytest

from worker_core.contracts import LotRecord
from worker_core.ingest_client import BatchFlusher, IngestClient, IngestClientError


def _mock_transport(handler):
    return httpx.Client(base_url="http://master.local:8000", transport=httpx.MockTransport(handler))


def test_flusher_triggers_on_500_rows_and_end_of_task():
    captured_reqs = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Content-Encoding"] == "gzip"
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        captured_reqs.append(body)
        return httpx.Response(
            200,
            json={
                "run_id": body["run_id"],
                "batch_seq": body["batch_seq"],
                "received_count": len(body["lots"]),
                "upserted_count": len(body["lots"]),
            },
        )

    with IngestClient("http://master.local:8000", client=_mock_transport(handler), sleep_fn=lambda _: None) as client:
        flusher = BatchFlusher(
            client=client,
            run_id="run-1",
            pipeline="keyword",
            site_id=3,
            site_name="allsurplus",
            keyword="Pipe",
            batch_size=500,
            flush_interval_sec=300.0,
        )
        df = pd.DataFrame(
            [
                {
                    "Lot_No": f"L-{i}",
                    "Item_Name": f"Pipe {i}",
                    "Description": "Desc",
                    "Location": "TX",
                    "Auction_Type": "Online",
                    "AuctionDate": "12/20/2026",
                    "Auctioneer": "Allsurplus",
                    "URL": f"https://example.com/{i}",
                    "Img_URL": f"https://example.com/{i}.jpg",
                }
                for i in range(1230)
            ]
        )
        flusher.add_dataframe(df)

    assert [len(r["lots"]) for r in captured_reqs] == [500, 500, 230]
    assert [r["is_final_batch"] for r in captured_reqs] == [False, False, True]
    assert [r["batch_seq"] for r in captured_reqs] == [1, 2, 3]
    assert flusher.total_upserted == 1230
    assert flusher.batches_sent == 3


def test_flusher_triggers_on_5_minute_interval():
    captured_reqs = []
    fake_now = [1000.0]

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        captured_reqs.append(body)
        return httpx.Response(
            200,
            json={
                "run_id": body["run_id"],
                "batch_seq": body["batch_seq"],
                "received_count": len(body["lots"]),
                "upserted_count": len(body["lots"]),
            },
        )

    with IngestClient("http://master.local:8000", client=_mock_transport(handler)) as client:
        flusher = BatchFlusher(
            client=client,
            run_id="run-slow",
            pipeline="alldata",
            site_id=9,
            site_name="hibid",
            batch_size=500,
            flush_interval_sec=300.0,
            clock=lambda: fake_now[0],
        )

        flusher.add(LotRecord(lot_no="1", item_name="Item 1"))
        flusher.add(LotRecord(lot_no="2", item_name="Item 2"))
        assert len(captured_reqs) == 0  # under 500 rows and under 5 minutes

        # Advance fake clock by 301 seconds (5+ minutes) -> next item triggers flush
        fake_now[0] += 301.0
        flusher.add(LotRecord(lot_no="3", item_name="Item 3"))
        assert len(captured_reqs) == 1
        assert len(captured_reqs[0]["lots"]) == 3
        assert captured_reqs[0]["is_final_batch"] is False

        # Add 1 more and close -> final flush
        flusher.add(LotRecord(lot_no="4", item_name="Item 4"))
        flusher.close()
        assert len(captured_reqs) == 2
        assert len(captured_reqs[1]["lots"]) == 1
        assert captured_reqs[1]["is_final_batch"] is True


def test_ingest_client_keeps_retrying_for_the_time_budget_with_heartbeats():
    calls = [0]
    down_for = [8]  # the API answers 503 this many times, then works

    def handler(request: httpx.Request) -> httpx.Response:
        calls[0] += 1
        if calls[0] <= down_for[0]:
            return httpx.Response(503, text="Service Unavailable")
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        return httpx.Response(200, json={"run_id": body["run_id"], "batch_seq": body["batch_seq"],
                                         "received_count": 1, "upserted_count": 1})

    now = [0.0]
    waits: list[float] = []
    beats: list[str] = []

    def sleep(sec):
        waits.append(sec)
        now[0] += sec

    def client(budget):
        return IngestClient("http://master.local:8000", client=_mock_transport(handler), max_retries=3,
                            backoff_base_sec=0.5, max_backoff_sec=30, retry_for_sec=budget,
                            sleep_fn=sleep, clock=lambda: now[0], on_wait=beats.append)

    def send(c):
        f = BatchFlusher(client=c, run_id="r", pipeline="alldata", site_id=1, site_name="aucto")
        f.add(LotRecord(lot_no="1", item_name="Pump"))
        return f.close()

    # Down for 8 answers (~ 1.5 min of waiting): more than 3 retries, but inside the 300 s budget.
    with client(300) as c:
        assert len(send(c)) == 1
    assert calls[0] == 9 and len(beats) == 8 and all(b == "api_retry:/api/v1/ingest/batch" for b in beats)
    assert waits[:7] == [0.5, 1, 2, 4, 8, 16, 30] and max(waits) == 30  # doubling, capped at 30 s

    # Still down after the budget: the job fails (Temporal retries it later; the keyword stays due).
    calls[0], now[0], down_for[0] = 0, 0.0, 10_000
    waits.clear()
    with client(120) as c, pytest.raises(IngestClientError, match=r"attempts \(\d+s\)"):
        send(c)
    assert sum(waits) <= 120


def test_ingest_client_retries_5xx_and_fails_fast_on_400():
    attempts = [0]

    def flaky_handler(request: httpx.Request) -> httpx.Response:
        attempts[0] += 1
        if attempts[0] < 3:
            return httpx.Response(503, text="Service Unavailable")
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "run_id": body["run_id"],
                "batch_seq": body["batch_seq"],
                "received_count": len(body["lots"]),
                "upserted_count": len(body["lots"]),
            },
        )

    with IngestClient(
        "http://master.local:8000",
        client=_mock_transport(flaky_handler),
        max_retries=3,
        backoff_base_sec=0.01,
        sleep_fn=lambda _: None,
    ) as client:
        flusher = BatchFlusher(client=client, run_id="r", pipeline="cloud", site_id=1, site_name="aucto", keyword="Pump")
        flusher.add(LotRecord(lot_no="1", item_name="Pump"))
        resps = flusher.close()
        assert len(resps) == 1
        assert attempts[0] == 3

    bad_attempts = [0]

    def bad_request_handler(_request: httpx.Request) -> httpx.Response:
        bad_attempts[0] += 1
        return httpx.Response(400, text="Bad contract")

    with IngestClient(
        "http://master.local:8000",
        client=_mock_transport(bad_request_handler),
        max_retries=3,
        sleep_fn=lambda _: None,
    ) as client:
        flusher = BatchFlusher(client=client, run_id="r2", pipeline="cloud", site_id=1, site_name="aucto", keyword="Pump")
        flusher.add(LotRecord(lot_no="1", item_name="Pump"))
        with pytest.raises(IngestClientError, match="400"):
            flusher.close()
        assert bad_attempts[0] == 1  # no retry on 4xx


def test_check_url_exists_caches_results():
    http_calls = [0]

    def handler(request: httpx.Request) -> httpx.Response:
        http_calls[0] += 1
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        return httpx.Response(
            200,
            json={"existing": {u: u.endswith("/known") for u in body["urls"]}},
        )

    with IngestClient("http://master.local:8000", client=_mock_transport(handler)) as client:
        assert client.check_url_exists("https://site.com/known") is True
        assert client.check_url_exists("https://site.com/known") is True  # served from cache
        assert client.check_url_exists("https://site.com/new") is False
        assert http_calls[0] == 2  # only 2 distinct URLs queried over HTTP


def test_images_are_downloaded_and_new_lots_renamed_like_legacy(tmp_path, monkeypatch):
    import io
    import urllib.request

    from worker_core import images, worker_filters
    from worker_core.ingest_client import row_dict_to_lot_record

    def fake_urlopen(url, timeout=None):
        if "broken" in url:
            raise OSError("404")
        return io.BytesIO(b"JPEGDATA")

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(images, "_IMAGE_DIR", None)
    assert worker_filters.saveImageInFolder("https://x/a.jpg", "s", "1") == "Not available"  # not configured

    worker_filters.configure_images(tmp_path)
    name = worker_filters.saveImageInFolder("https://x/a.jpg", "govdeals", "A/7")
    assert name.startswith("govdeals_A_7_")  # legacy <site>_<lot>_<second>, "/" made file-safe
    assert (tmp_path / "raw" / f"{name}.jpg").read_bytes() == b"JPEGDATA"
    assert worker_filters.saveImageInFolder("https://x/broken.jpg", "govdeals", "8") == "Not available"
    assert worker_filters.saveImageInFolder("N/A", "govdeals", "9") == "Not available"
    assert sorted(p.name for p in (tmp_path / "raw").iterdir()) == [f"{name}.jpg"]  # no half files

    assert row_dict_to_lot_record({"Lot_No": "7", "imageName": name}).image_name == name

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        return httpx.Response(200, json={
            "run_id": body["run_id"], "batch_seq": body["batch_seq"], "received_count": 1,
            "upserted_count": 1, "inserted_images": {name: 4242},
        })

    with IngestClient("http://master.local:8000", client=_mock_transport(handler), sleep_fn=lambda _: None) as client:
        flusher = BatchFlusher(client=client, run_id="r", pipeline="keyword", site_id=3, site_name="govdeals",
                               keyword="Pipe")
        flusher.add_dataframe(pd.DataFrame([{"Lot_No": "7", "Item_Name": "Lathe", "imageName": name}]))

    assert (tmp_path / "processed" / "4242.jpg").read_bytes() == b"JPEGDATA"
    assert not (tmp_path / "raw" / f"{name}.jpg").exists()
