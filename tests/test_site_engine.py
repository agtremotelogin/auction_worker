"""Site engine tests: settings validation, field rules and the scrape flow (fake browser, no Chrome)."""

from __future__ import annotations

import re
import textwrap
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from site_engine import (
    ConfigError,
    EngineServices,
    SiteBlockedError,
    SiteLayoutError,
    SiteRunner,
    all_config_paths,
    find_site_config,
    load_site_config,
)
from site_engine.config import FieldSpec
from site_engine.fields import finish_value, read_fields
from site_engine.hooks import countdown_to_date, month_day_to_date, unix_time_to_date, weekday_to_date
from site_engine.locator import parse_locator

REAL_CONFIGS = Path(__file__).resolve().parent.parent / "site_configs"


# ---- helpers ------------------------------------------------------------------------------------

def write(root: Path, rel: str, body: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(body), encoding="utf-8")
    return path


BASIC = """
    start_url = "https://example.com/"
    [search]
    box = "css:input#q"
    [page]
    items = "css:div.card"
    no_results = "text:Nothing found"
    [fields]
    URL = { find = "css:a @href", required = true }
    Item_Name = { find = "css:h3", required = true }
    Lot_No = { from = "URL", regex = 'lot/(\\d+)' }
    Auction_Type = { value = "For Auction" }
    [paging]
    type = "next_click"
    next = "link:Next"
"""


def load(tmp_path: Path, body: str = BASIC, pipeline: str = "keyword"):
    return load_site_config(write(tmp_path, f"{pipeline}/site.toml", body), pipeline, root=tmp_path)


class FakeBrowser:
    """Pages of cards. A card is {selector text: value}; detail pages are {url: {selector: value}}."""

    def __init__(self, pages, no_results=False, details=None, blocked=False):
        self.pages = pages
        self.page = 0
        self.no_results = no_results
        self.details = details or {}
        self.blocked = blocked
        self.url = ""
        self.typed = None
        self.quit_called = False

    # navigation
    def open(self, url):
        self.url = url
        if self.blocked:
            raise SiteBlockedError("blocked")

    @property
    def current_url(self):
        return self.url

    def pause(self, seconds):
        pass

    def quit(self):
        self.quit_called = True

    # reading
    def find_all(self, locator, within=None):
        if locator.raw == "css:div.card":
            return [] if self.no_results else list(self.pages[self.page])
        return []

    def read(self, locator, within=None):
        source = within if within is not None else self.details.get(self.url, {})
        return source.get(locator.raw)

    def count(self, locator):
        return len(self.find_all(locator))

    def signature(self, items):
        return f"{self.page}|{self.typed}"

    def wait_for_any(self, locators, seconds):
        if self.no_results:
            return 1 if len(locators) > 1 else None
        return 0 if self.pages and self.pages[self.page] else None

    def wait_until(self, condition, seconds):
        return condition()

    def wait_stable(self, items, seconds, quiet=1.0):
        return True

    # actions
    def click(self, locator, skip_disabled=False):
        if locator.raw == "link:Next" and self.page + 1 < len(self.pages):
            self.page += 1
            return True
        return False

    def type_text(self, box, text, submit):
        self.typed = text

    def dismiss(self, popups, frames=()):
        return 0

    def scroll_to_bottom(self):
        pass

    def scroll_into_view(self, el):
        pass

    def raise_if_blocked(self, title_only=False):
        pass


def card(n, title="Steel Pipe 4in"):
    return {"css:a @href": f"https://example.com/lot/{n}", "css:h3": title}


def run(config, browser, keyword="Pipe", **service_kw):
    services = EngineServices(new_driver=lambda: None, make_browser=lambda _d: browser, **service_kw)
    return SiteRunner(config, services, site_name="example").run(keyword)


# ---- selectors ----------------------------------------------------------------------------------

def test_locator_parsing():
    assert parse_locator("css:h3 a @href").attr == "href"
    assert parse_locator("div.card").kind == "css"  # no prefix = CSS
    assert parse_locator("link:Next").selenium() == ("link text", "Next")
    by, value = parse_locator("xpath://b").selenium(relative=True)
    assert value == ".//b"  # inside a card: always relative (legacy first-card bug)
    assert parse_locator("text:Item Location").selenium(relative=True)[1].startswith(".//*")
    with pytest.raises(ConfigError):
        parse_locator("css:", "fields.URL")


# ---- settings validation ------------------------------------------------------------------------

def test_valid_settings_load(tmp_path):
    cfg = load(tmp_path)
    assert cfg.name == "site" and cfg.pipeline == "keyword" and cfg.needs_keyword
    assert cfg.output.images is True and cfg.output.prefilter == ("Item_Name",)  # keyword defaults


def test_unknown_setting_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="unknown setting"):
        load(tmp_path, BASIC.replace('[paging]', '[paging]\nmax_page = 3'))


def test_unknown_field_name_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="unknown field"):
        load(tmp_path, BASIC.replace("[fields]", "[fields]\nTitle = \"css:h3\""))


def test_keyword_settings_need_a_search(tmp_path):
    body = BASIC.replace('[search]\n    box = "css:input#q"', "")
    with pytest.raises(ConfigError, match="search"):
        load(tmp_path, body)


def test_alldata_settings_must_not_search(tmp_path):
    with pytest.raises(ConfigError, match="must not search"):
        load(tmp_path, BASIC, pipeline="alldata")


def test_from_must_refer_to_an_earlier_field(tmp_path):
    body = BASIC.replace("[fields]", "[fields]\nLocation = { from = \"Auctioneer\" }")
    with pytest.raises(ConfigError, match="must be a field read before it"):
        load(tmp_path, body)


def test_unknown_hook_is_rejected(tmp_path):
    with pytest.raises(ConfigError, match="unknown hook"):
        load(tmp_path, BASIC.replace('Item_Name = { find = "css:h3", required = true }',
                                     'Item_Name = { find = "css:h3", hook = "nope" }'))


def test_extends_merges_platform_template(tmp_path):
    write(tmp_path, "platforms/plat.toml", BASIC.replace('start_url = "https://example.com/"',
                                                         'start_url = "{base_url}/Public/"'))
    path = write(tmp_path, "keyword/one.toml", """
        extends = "platforms/plat"
        base_url = "https://bid.one.com"
        [fields]
        Auctioneer = { value = "one" }
    """)
    cfg = load_site_config(path, "keyword", root=tmp_path)
    assert cfg.start_url == "https://bid.one.com/Public/"
    assert set(cfg.fields) >= {"URL", "Item_Name", "Auctioneer"}  # merged, not replaced


def test_registry_finds_settings_case_insensitively_and_respects_enabled(tmp_path):
    write(tmp_path, "keyword/MySite.toml", BASIC)
    assert find_site_config(tmp_path, "Scripts", "mysite.py") is not None
    assert find_site_config(tmp_path, "AllDataScript", "mysite.py") is None  # other pipeline
    write(tmp_path, "keyword/off.toml", "enabled = false\n" + textwrap.dedent(BASIC))
    assert find_site_config(tmp_path, "Scripts", "off.py") is None  # disabled -> legacy script


def test_all_real_settings_files_are_valid():
    paths = all_config_paths(REAL_CONFIGS)
    assert paths, "no settings files found"
    for pipeline, path in paths:
        load_site_config(path, pipeline, root=REAL_CONFIGS)


# ---- field rules --------------------------------------------------------------------------------

def test_field_regex_date_hook_and_default():
    spec = FieldSpec(name="AuctionDate", regex=__import__("re").compile(r"([A-Z][a-z]+ \d{1,2} \d{4})"),
                     date_formats=("%b %d %Y",))
    assert finish_value(spec, " : Thu Dec 31 2026 10:32 PM") == "12/31/2026"
    assert finish_value(FieldSpec(name="Location", default="N/A"), "   ") == "N/A"
    assert finish_value(FieldSpec(name="Lot_No", hook="digits"), "Lot # 0012") == "0012"


def test_countdown_hook():
    now = datetime(2026, 12, 23, 10, 0)
    assert countdown_to_date("1D, 3H, 34M", now=now) == "12/24/2026"
    assert countdown_to_date("13 days 6 hours", now=now) == "01/05/2027"
    assert countdown_to_date("Closed", now=now) == ""


def test_month_day_hook_adds_the_right_year():
    now = datetime(2026, 12, 23, 10, 0)
    assert month_day_to_date("December 30", now=now) == "12/30/2026"
    assert month_day_to_date("January 11", now=now) == "01/11/2027"  # already passed -> next year
    assert month_day_to_date("Dec 20", now=now) == "12/20/2026"  # a few days ago stays this year
    assert month_day_to_date("Closed", now=now) == ""


def test_required_field_missing_is_reported():
    specs = {"URL": FieldSpec(name="URL", find=(parse_locator("css:a @href"),), required=True)}
    values, missing = read_fields(specs, lambda loc, within: None, within={})
    assert missing == ["URL"] and values["URL"] == ""


# ---- scrape flow --------------------------------------------------------------------------------

def test_engine_reads_all_pages_and_builds_legacy_table(tmp_path):
    cfg = load(tmp_path)
    browser = FakeBrowser([[card(1), card(2)], [card(3), card(2)]])  # lot 2 shows twice
    result = run(cfg, browser)
    assert browser.typed == "Pipe" and browser.quit_called
    assert result.stats.pages == 2 and result.stats.duplicates == 1
    assert result.raw_count == 3
    assert list(result.frame.columns)[:3] == ["Lot_No", "Item_Name", "Description"]
    assert result.frame["Lot_No"].tolist() == ["1", "2", "3"]
    assert result.frame["Item_Name"].iloc[0] == '"Steel Pipe 4in"'  # legacy quoting
    assert result.frame["Auction_Type"].iloc[0] == "For Auction"


def test_no_results_marker_means_empty_not_error(tmp_path):
    result = run(load(tmp_path), FakeBrowser([], no_results=True))
    assert result.stats.no_results and result.frame.empty and result.raw_count == 0


def test_changed_layout_raises(tmp_path):
    broken = [{"css:h3": "title only"}]  # no URL in any card
    with pytest.raises(SiteLayoutError, match="missing required"):
        run(load(tmp_path), FakeBrowser([broken]))


def test_failed_run_leaves_chrome_open_only_when_asked(tmp_path):
    broken = [{"css:h3": "title only"}]
    default = FakeBrowser([broken])
    with pytest.raises(SiteLayoutError):
        run(load(tmp_path), default)
    assert default.quit_called  # CLI / standalone: the engine closes Chrome itself

    for_worker = FakeBrowser([broken])
    with pytest.raises(SiteLayoutError):
        run(load(tmp_path), for_worker, quit_on_error=False)
    assert not for_worker.quit_called  # the worker saves the page, then closes Chrome

    ok = FakeBrowser([[card(1)]])
    run(load(tmp_path), ok, quit_on_error=False)
    assert ok.quit_called  # a successful run always closes Chrome


def test_blocked_site_raises_blocked_error(tmp_path):
    with pytest.raises(SiteBlockedError):
        run(load(tmp_path), FakeBrowser([[card(1)]], blocked=True))


def test_prefilter_detail_pages_and_images(tmp_path):
    body = BASIC + """
    [detail]
    [detail.fields]
    Description = "css:div.desc"
    """
    cfg = load(tmp_path, body)
    pages = [[card(1), card(2, title="Office chair")]]
    details = {"https://example.com/lot/1": {"css:div.desc": "Schedule 40 & more!"}}
    saved = []

    def prefilter(df, cols, kw):
        assert cols == ["Item_Name"]
        return df[df["Item_Name"].str.contains(kw, case=False)]

    def save_image(img, site, lot):
        saved.append(lot)
        return f"{site}_{lot}"

    result = run(cfg, FakeBrowser(pages, details=details), prefilter=prefilter, save_image=save_image)
    assert len(result.frame) == 1 and result.raw_count == 2  # chair filtered out before detail pages
    assert result.stats.detail_pages == 1
    assert result.frame["Description"].iloc[0] == '"Schedule 40  more"'  # special chars removed
    assert result.frame["imageName"].iloc[0] == "Not available"  # no Img_URL -> no download
    assert saved == []


def test_alldata_skips_urls_already_in_db(tmp_path):
    body = BASIC.replace('[search]\n    box = "css:input#q"', "")
    cfg = load(tmp_path, body, pipeline="alldata")
    assert cfg.output.skip_seen and not cfg.output.images  # All Data defaults
    result = run(cfg, FakeBrowser([[card(1), card(2)]]), keyword="",
                 is_seen=lambda url: url.endswith("/1"))
    assert result.frame["URL"].tolist() == ["https://example.com/lot/2"]
    assert result.stats.already_seen == 1


def test_missing_keyword_is_a_config_error(tmp_path):
    with pytest.raises(ConfigError, match="keyword is required"):
        run(load(tmp_path), FakeBrowser([[card(1)]]), keyword="")


def test_output_has_every_standard_column_in_order(tmp_path):
    result = run(load(tmp_path), FakeBrowser([[card(1)]]))
    assert list(result.frame.columns) == [
        "Lot_No", "Item_Name", "Description", "Location", "Auction_Type",
        "AuctionDate", "Auctioneer", "URL", "Img_URL", "imageName",
    ]
    assert isinstance(result.frame, pd.DataFrame) and not result.frame.isna().any().any()


# ---- worker hook-up -----------------------------------------------------------------------------

def _task(**kw):
    from worker_core.contracts import ScrapeUnitTask

    base = dict(
        contract_version="1.0", run_id="run-x", pipeline="keyword", site_id=1, site_name="site",
        site_category=None, script_folder="Scripts", script_name="site.py", keyword="Pipe",
    )
    base.update(kw)
    return ScrapeUnitTask(**base)


def test_worker_picks_engine_only_when_settings_exist_and_switch_is_on(tmp_path):
    from worker_core.config import WorkerSettings
    from worker_core.scraper_adapter import site_engine_config

    write(tmp_path, "site_configs/keyword/site.toml", BASIC)
    on = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    off = WorkerSettings(_env_file=None, worker_root_dir=tmp_path, site_engine_enabled=False)

    assert site_engine_config(_task(), on) is not None
    assert site_engine_config(_task(script_name="other.py"), on) is None  # no settings -> legacy
    assert site_engine_config(_task(), off) is None  # emergency switch -> legacy
    assert site_engine_config(_task(site_link_url="https://x/sub"), on) is None  # sub-link units -> legacy


def test_worker_routes_site_to_engine_and_saves_rows(tmp_path, monkeypatch):
    import gzip
    import json

    import httpx

    from worker_core import scraper_adapter
    from worker_core.config import WorkerSettings
    from worker_core.ingest_client import IngestClient

    write(tmp_path, "site_configs/keyword/site.toml", BASIC)  # no legacy script file exists at all
    frame = pd.DataFrame([{"URL": "https://example.com/lot/1", "Item_Name": "Steel Pipe"}])
    seen = {}

    def fake_engine(config, task, rules, heartbeat_fn=None):
        seen["site"] = config.name
        return 1, frame

    monkeypatch.setattr(scraper_adapter, "run_site_engine", fake_engine)
    uploaded = []

    def handler(request):
        body = json.loads(gzip.decompress(request.content).decode("utf-8"))
        uploaded.append(body)
        n = len(body["lots"])
        return httpx.Response(200, json={"run_id": body["run_id"], "batch_seq": body["batch_seq"],
                                         "received_count": n, "upserted_count": n})

    settings = WorkerSettings(_env_file=None, worker_root_dir=tmp_path)
    client = httpx.Client(base_url="http://master.local", transport=httpx.MockTransport(handler))
    with IngestClient("http://master.local", client=client) as ingest:
        stats = scraper_adapter.execute_scrape_unit_with_adapter(_task(), settings, ingest)

    assert seen["site"] == "site"
    assert stats.raw_count == 1 and stats.inserted_count == 1
    assert uploaded[0]["lots"][0]["url"] == "https://example.com/lot/1"


def test_legacy_quoting_leaves_no_empty_quotes():
    from site_engine.engine import _legacy_quoted

    assert _legacy_quoted("Steel Pipe!") == '"Steel Pipe"'
    assert _legacy_quoted("*******") == ""
    assert _legacy_quoted("N/A") == "N/A"
    assert _legacy_quoted("") == ""


def test_page_links_can_click_numbered_buttons(tmp_path):
    from site_engine.paging import PagingContext, advance

    body = BASIC.replace('type = "next_click"\n    next = "link:Next"',
                         'type = "page_links"\n    next = "xpath://button[normalize-space()=\'{page}\']"')
    config = load(tmp_path, body)
    clicked = []

    class Pager:
        def signature(self, items):
            return str(len(clicked))

        def click(self, loc, skip_disabled=False):
            clicked.append(loc.value)
            return loc.value == "//button[normalize-space()='2']"

        def wait_until(self, condition, seconds):
            return condition()

    ctx = PagingContext(Pager(), config, page_no=1, start_url="", results_url="", keyword="")
    assert advance(ctx) is True
    assert clicked[0] == "//button[normalize-space()='2']"


def test_paging_stops_when_pages_only_repeat_old_lots(tmp_path):
    # one repeated page is allowed (bidonequipment shows page 1 again once); two in a row = stop
    pages = [[card(1), card(2)], [card(1)], [card(3)], [card(3)], [card(1)], [card(9)]]
    result = run(load(tmp_path), FakeBrowser(pages))
    assert result.raw_count == 3  # lot 9 on page 6 is never reached
    assert result.stats.pages == 5


def test_empty_detail_value_keeps_the_card_value(tmp_path):
    body = BASIC + """
    [detail]
    [detail.fields]
    Item_Name = "css:h1"
    """
    pages = [[card(1), card(2, title="Pipe rack")]]
    details = {"https://example.com/lot/1": {"css:h1": "Steel Pipe 4in, schedule 40"}}  # lot 2: no h1
    result = run(load(tmp_path, body), FakeBrowser(pages, details=details))
    assert result.frame["Item_Name"].tolist() == ['"Steel Pipe 4in schedule 40"', '"Pipe rack"']


def test_block_page_while_paging_fails_instead_of_looking_like_the_end(tmp_path):
    class BlockedOnPage2(FakeBrowser):
        def raise_if_blocked(self, title_only=False):
            if self.page == 1:
                raise SiteBlockedError("title: just a moment")

    with pytest.raises(SiteBlockedError):
        run(load(tmp_path), BlockedOnPage2([[card(1)], []]))


def test_from_list_takes_the_first_field_with_a_value():
    specs = {
        "_end_date": FieldSpec(name="_end_date", find=(parse_locator("css:.d"),),
                               regex=re.compile(r"(\d{4}-\d{2}-\d{2})"), date_formats=("%Y-%m-%d",)),
        "_ends_in": FieldSpec(name="_ends_in", find=(parse_locator("css:.d"),), hook="countdown_to_date"),
        "AuctionDate": FieldSpec(name="AuctionDate", source=("_end_date", "_ends_in")),
    }
    read = lambda card: read_fields(specs, lambda loc, within: within.get(loc.raw), card)[0]["AuctionDate"]
    assert read({"css:.d": "Ends 2027-01-05"}) == "01/05/2027"
    assert read({"css:.d": "Ending In: 2d 3h"}) == countdown_to_date("2d 3h")


def test_day_month_and_unix_time_hooks():
    now = datetime(2026, 12, 23)
    assert month_day_to_date("19 Jan", now) == "01/19/2027"
    assert month_day_to_date("Bidding ends: 24 Dec", now) == "12/24/2026"
    assert month_day_to_date("Thursday", now) == ""
    assert month_day_to_date("ends 12/29", now) == "12/29/2026"     # US month/day, no year
    assert month_day_to_date("ends 1/5", now) == "01/05/2027"
    assert month_day_to_date("ends 12/29/2026", now) == ""          # has a year: not this hook's job
    assert unix_time_to_date("1800364320") == "01/19/2027"
    assert unix_time_to_date("1800364320000") == "01/19/2027"
    assert unix_time_to_date("soon") == ""


def test_no_results_text_while_loading_is_not_trusted(tmp_path):
    class SlowResults(FakeBrowser):
        calls = 0

        def wait_for_any(self, locators, seconds):
            SlowResults.calls += 1
            if SlowResults.calls == 1:
                return 1  # first look: only the "no results" text is there
            return 0  # then the lots show up

    result = run(load(tmp_path), SlowResults([[card(1), card(2)]]))
    assert not result.stats.no_results and result.raw_count == 2


def test_search_open_is_clicked_before_typing(tmp_path):
    body = BASIC.replace('box = "css:input#q"', 'open = "css:button.show-search"\n    box = "css:input#q"')
    cfg = load(tmp_path, body)
    assert cfg.search.open.raw == "css:button.show-search"

    class Recorder(FakeBrowser):
        def click(self, locator, skip_disabled=False):
            self.actions = getattr(self, "actions", []) + [locator.raw]
            return locator.raw == "css:button.show-search" or super().click(locator, skip_disabled)

        def type_text(self, box, text, submit):
            self.actions = getattr(self, "actions", []) + ["type"]
            super().type_text(box, text, submit)

    browser = Recorder([[card(1)]])
    run(cfg, browser)
    assert browser.actions[:2] == ["css:button.show-search", "type"]

    class NoOpener(FakeBrowser):
        def click(self, locator, skip_disabled=False):
            return False

    with pytest.raises(SiteLayoutError, match="search opener not found"):
        run(cfg, NoOpener([[card(1)]]))


def test_popup_frames_are_passed_to_dismiss(tmp_path):
    body = BASIC.replace('no_results = "text:Nothing found"',
                         'no_results = "text:Nothing found"\n    popups = ["css:button.close"]\n'
                         '    popup_frames = ["css:iframe.signup"]')
    cfg = load(tmp_path, body)
    assert [f.raw for f in cfg.page.popup_frames] == ["css:iframe.signup"]

    class Recorder(FakeBrowser):
        seen = []

        def dismiss(self, popups, frames=()):
            Recorder.seen.append(([p.raw for p in popups], [f.raw for f in frames]))
            return 0

    run(cfg, Recorder([[card(1)]]))
    assert Recorder.seen and all(s == (["css:button.close"], ["css:iframe.signup"]) for s in Recorder.seen)


def test_clock_countdown_and_weekday_hooks():
    now = datetime(2026, 12, 23, 22, 0)  # a Wednesday, 10 pm
    assert countdown_to_date("02:45:28", now) == "12/24/2026"   # 2h45m left -> past midnight
    assert countdown_to_date(" 00:30:00 ", now) == "12/23/2026"
    assert countdown_to_date("20 Jan at 20:47", now) == ""      # not a countdown
    assert weekday_to_date("Monday at 13:00", now) == "12/28/2026"
    assert weekday_to_date("Wednesday at 23:00", now) == "12/23/2026"  # today's name = today
    assert weekday_to_date("Tomorrow 10:00", now) == "12/24/2026"
    assert weekday_to_date("20 Jan at 20:47", now) == ""


def test_a_stop_request_is_never_swallowed_by_the_engine():
    from site_engine.browser import SeleniumBrowser

    class CancelledError(Exception):  # same name as Temporal's cancel / worker-stop error
        pass

    class Driver:
        def __init__(self, exc):
            self.exc = exc

        def find_elements(self, by, value):
            raise self.exc

        def set_page_load_timeout(self, *_):
            pass

    loc = parse_locator("css:div.lot")
    assert SeleniumBrowser(Driver(RuntimeError("stale element"))).find_all(loc) == []  # page noise: swallowed
    with pytest.raises(CancelledError):
        SeleniumBrowser(Driver(CancelledError("worker stopping"))).find_all(loc)  # a stop: passed on


def test_server_error_pages_are_reported_as_site_down_not_layout_change():
    from site_engine.browser import SeleniumBrowser
    from site_engine.errors import SiteDownError

    class Driver:
        def __init__(self, title):
            self.title, self.current_url = title, "https://example.com/search"

        def execute_script(self, *_):
            return ""

    def check(title):
        browser = SeleniumBrowser.__new__(SeleniumBrowser)  # skip window sizing
        browser.driver = Driver(title)
        browser.raise_if_blocked(title_only=True)

    for down in ("taylorandmartin.com | 526: Invalid SSL certificate", "502 Bad Gateway",
                 "503 Service Temporarily Unavailable", "example.com | 522: Connection timed out"):
        with pytest.raises(SiteDownError, match="down or broken"):
            check(down)
    for normal in ("500 Trucks for sale | Example Auctions", "Search results: truck", ""):
        check(normal)  # normal pages are not mistaken for an outage
    with pytest.raises(SiteBlockedError):
        check("Just a moment...")  # a bot check is still "blocked"


def test_a_page_that_never_finishes_loading_is_used_after_the_limit():
    from selenium.common.exceptions import TimeoutException

    from site_engine import browser as browser_mod

    calls = []

    class Driver:
        title, current_url = "Lots", "https://example.com"

        def set_page_load_timeout(self, sec):
            calls.append(("limit", sec))

        def get_window_size(self):
            return {"width": 1920, "height": 1080}

        def maximize_window(self):
            pass

        def get(self, url):
            raise TimeoutException("still loading")

        def execute_script(self, script, *_):
            calls.append(("script", script))
            return ""

    b = browser_mod.SeleniumBrowser(Driver())
    b.open("https://example.com/search")  # no error: carry on with what has loaded
    assert ("limit", browser_mod.PAGE_LOAD_LIMIT_SEC) in calls
    assert browser_mod.PAGE_LOAD_LIMIT_SEC < 120  # under Selenium's own call timeout
    assert ("script", "window.stop();") in calls
