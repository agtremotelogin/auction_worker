"""Versioned Temporal & Data-Plane contracts shared across auction-master and auction-worker.

Keep this file identical across both repositories for CONTRACT_VERSION compatibility.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

CONTRACT_VERSION = "1.0"

PipelineKind = Literal["keyword", "alldata", "cloud"]

# Scrape parallelism defaults (override with MAX_PARALLEL_SITES / KEYWORDS_PER_SITE).
DEFAULT_MAX_PARALLEL_SITES = 10
DEFAULT_KEYWORDS_PER_SITE = 1
ScriptFolder = Literal["Scripts", "AllDataScript"]

# Temporal Task Queues (Master <-> Worker strict 1-to-1 per pipeline)
MASTER_QUEUE_KEYWORD = "master-keyword"
MASTER_QUEUE_ALLDATA = "master-alldata"
MASTER_QUEUE_CLOUD = "master-cloud"

WORKER_QUEUE_KEYWORD = "worker-keyword"
WORKER_QUEUE_ALLDATA = "worker-alldata"
WORKER_QUEUE_CLOUD = "worker-cloud"

PIPELINE_MASTER_QUEUES: dict[str, str] = {
    "keyword": MASTER_QUEUE_KEYWORD,
    "alldata": MASTER_QUEUE_ALLDATA,
    "cloud": MASTER_QUEUE_CLOUD,
}

PIPELINE_WORKER_QUEUES: dict[str, str] = {
    "keyword": WORKER_QUEUE_KEYWORD,
    "alldata": WORKER_QUEUE_ALLDATA,
    "cloud": WORKER_QUEUE_CLOUD,
}

# Temporal Activity Names
ACTIVITY_DISCOVER_SUB_LINKS = "discover_sub_links"
ACTIVITY_EXECUTE_SCRAPE_UNIT = "execute_scrape_unit"

ACTIVITY_FETCH_DUE_SITES = "fetch_due_sites"
ACTIVITY_FETCH_DUE_KEYWORDS = "fetch_due_keywords"
ACTIVITY_FETCH_PENDING_CLOUD_KEYWORDS = "fetch_pending_cloud_keywords"
ACTIVITY_LOAD_FILTER_RULES = "load_filter_rules"
ACTIVITY_CREATE_JOB_RUN = "create_job_run"
ACTIVITY_RECORD_STEP_EVENT = "record_step_event"
ACTIVITY_FINALIZE_JOB_RUN = "finalize_job_run"
ACTIVITY_MARK_KEYWORD_COMPLETED = "mark_keyword_completed"
ACTIVITY_MARK_SITE_STATUS = "mark_site_status"


@dataclass
class FilterRuleSet:
    """Keyword filtering rules loaded from PostgreSQL `filterkeywords`."""

    negative_positive: dict[str, tuple[list[str], list[str]]] = field(default_factory=dict)
    mandatory: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class SiteDefinition:
    """Site metadata fetched from `sitemaster` or `sitemastercloud`."""

    site_id: int
    site_name: str
    site_category: str | None
    script_name: str
    sub_script_name: str | None = None
    frequency: int = 1


@dataclass
class StepLogEvent:
    """Structured step-level telemetry payload for failure visibility."""

    run_id: str
    pipeline: PipelineKind
    site_name: str
    step_name: str
    status: Literal["started", "completed", "failed"]
    keyword: str | None = None
    attempt: int = 1
    target_url: str | None = None
    error_type: str | None = None
    error_message: str | None = None
    traceback: str | None = None


@dataclass
class SubLinkDiscoveryTask:
    """Control-plane payload asking a worker to discover `multiAuctionLink` URLs."""

    contract_version: str
    run_id: str
    pipeline: PipelineKind
    site_id: int
    site_name: str
    sub_script_name: str


@dataclass
class SubLinkDiscoveryResult:
    """Discovered auction event URLs for a `multiAuctionLink` site."""

    urls: list[str] = field(default_factory=list)
    error: StepLogEvent | None = None


@dataclass
class ScrapeUnitTask:
    """Control-plane task (<10 KB) dispatched from Master Workflow to Worker."""

    contract_version: str
    run_id: str
    pipeline: PipelineKind
    site_id: int
    site_name: str
    site_category: str | None
    script_folder: ScriptFolder
    script_name: str
    keyword: str | None = None
    site_link_url: str | None = None
    filter_rules: FilterRuleSet | None = None
    master_api_url: str | None = None


@dataclass
class ScrapeUnitResult:
    """Lightweight Control-plane result (<10 KB); lots already went to Master API."""

    run_id: str
    pipeline: PipelineKind
    site_id: int
    site_name: str
    keyword: str | None = None
    raw_count: int = 0
    filtered_count: int = 0
    inserted_count: int = 0
    batches_sent: int = 0
    status: Literal["completed", "no_data", "failed"] = "completed"
    error: StepLogEvent | None = None


@dataclass
class LotRecord:
    """Normalized lot row sent over the Master FastAPI Data Plane."""

    lot_no: str
    item_name: str
    description: str = ""
    location: str = ""
    auction_type: str = ""
    auction_date: str = ""
    auctioneer: str = ""
    url: str = ""
    img_url: str = ""
    customer_record_id: str | None = None
    search_item_in_quote: str | None = None
    extract_date: str | None = None
    # Name of the lot image the worker downloaded (legacy `saveImageInFolder`), "" if none.
    image_name: str = ""


@dataclass
class IngestBatchRequest:
    """Data-plane payload sent by Workers to Master `POST /api/v1/ingest/batch`."""

    contract_version: str
    run_id: str
    pipeline: PipelineKind
    site_id: int
    site_name: str
    keyword: str | None
    batch_seq: int
    is_final_batch: bool
    raw_total_for_unit: int = 0
    lots: list[LotRecord] = field(default_factory=list)


@dataclass
class IngestBatchResponse:
    """Data-plane acknowledgment returned by Master `POST /api/v1/ingest/batch`."""

    run_id: str
    batch_seq: int
    received_count: int
    upserted_count: int
    # Keyword pipeline: image name -> Lot_Id of each newly inserted lot that has an image, so the
    # worker can rename it to `processed/<Lot_Id>.jpg` like the legacy master did.
    inserted_images: dict[str, int] = field(default_factory=dict)


@dataclass
class CheckUrlsRequest:
    """Data-plane payload for `uniqueLotNo` lookup (`POST /api/v1/lots/check-urls`)."""

    urls: list[str] = field(default_factory=list)


@dataclass
class CheckUrlsResponse:
    """Map of URL -> True (already in `extracteddata`) / False."""

    existing: dict[str, bool] = field(default_factory=dict)


@dataclass
class PipelineTriggerInput:
    """Input for starting a pipeline workflow on Temporal Cloud."""

    pipeline: PipelineKind
    site_ids: list[int] | None = None
    keywords: list[str] | None = None
    cursor_index: int = 0
    # Set from the master .env when triggered and carried through continue-as-new, so a
    # running workflow never changes its limits halfway (Temporal replays must match).
    max_parallel_sites: int = DEFAULT_MAX_PARALLEL_SITES
    keywords_per_site: int = DEFAULT_KEYWORDS_PER_SITE
    # Custom search attributes that exist in the Temporal namespace (checked at trigger time,
    # e.g. "FailedUnits"): workflows set only these, so a missing one never breaks a run.
    search_attributes: list[str] | None = None
