# Site engine: research and plan

Goal: replace the ~208 hand-written site scripts with **one engine + a short settings file per site**.
Full per-script details: [site_scripts_catalog.csv](site_scripts_catalog.csv) (one row per script in use:
search, list item, fields, paging, detail page, quirks, platform, fit).

## 1. What is in use today

| | Keyword (+ Cloud) | All Data |
|---|---|---|
| Sites (DB) | 99 | 139 |
| Script files used | 98 (`Scripts/`) | 110 (`AllDataScript/`) |
| Sites whose script file is missing | 1 (machinio) | **25** (DB points to keyword-only names, so they always fail) |
| Unused files in the folder | 50 | 6 |
| Easy / medium / hard to move | 67 / 28 / 3 | 90 / 19 / 1 |

Cloud uses the same `Scripts/` files as keyword. Which script a site uses comes from the DB
(`SiteMaster.ScriptName` / `allDataScriptName`), and we don't change the DB.

## 2. They are (almost) all the same program

Every script does: open page -> (keyword: type in search box | All Data: open an "all lots" page)
-> optional popup close -> list of lot cards -> read fields per card -> next page -> optional
detail page per lot -> build table -> filter. No logins, no new tabs; 1 unhandled iframe (labx).

| Pattern | Keyword | All Data |
|---|---|---|
| Search: type + click / type + Enter / keyword in URL | 76 / 17 / 5 | (empty search or "all lots" URL) |
| Paging: count then loop / next click / page links / URL param / none / scroll or load more | 28 / 25 / 17 / 7 / 18 / 1 | 44 / 23 / 19 / 8 / 7 / 8 |
| Opens each lot's detail page | 74 | 89 |

**Keyword vs All Data:** of the sites that have both, about 72 of 84 use the **same lot-card
selectors**; All Data is mostly "keyword search with an empty term".

**Platform families** (one template covers the group):

| Family | Sites (both pipelines) |
|---|---|
| lot-tile (`/search/lots/all-sales/`, `card lot-tile`) | ~28 files: alexander, pearce, bidderone, comasmontgomery, fowler, greatlakes, hostetter, houseauction, ironhorse, kaufman, sheridan, theauctionteam, aumann, espe, fordbrothers, marknet, taylor, rowell, soldasap ... |
| ASP.NET `/Public` (`txtSearch`) | twinportsbid, wisconsinsurplus, obenauf, oberman, smccompany |
| AuctionWorx (`/Browse`) | biddergy, auctionbyobrien, municibid, machinerymax, machinetoolbids, mesauctions, dukeenergy |
| `items/page/N` (schema.org Offer) | auctionsinternational, inventorymaterialmg, mclemore, westauction, northstate, tays |
| BidWrangler-style / base64 search | bid2buy, bidauctionmasters, hansen, chrishill, alaskapremier, auctionmasters |
| BidSpotter (ATG) | bidSpotter, bidSpotterUK, ibidder |
| Others (pairs) | allsurplus=godove(=govdeals), bidbrown+eddisons, mdavisgroup+ncm, orbitbid+repocast, mcbid+premiermachinery, rollerauction+yellowtag, soldtiger+yarbro |

## 3. Why so many sites fail: often the script, not the site

Checked in code (examples):
- **Lot_No built before the "already seen" check** (~32 All Data scripts): an already-saved lot crashes the run (IndexError).
- **One page of results = nothing**: lot-tile family sets `loops=0` when there is no page list.
- **`//` XPath inside a card** (~20): every row gets the first card's values (silently wrong data).
- **Wrong variable / leftovers**: bidSpotterUK loop count always 0; `keyword` used in All Data scripts; wrong column counts; undefined names (btmIndustrial, twinportsbid, bidbrown).
- **Only page 1** or hard-coded page counts; some loops never end; one script loops per item, not per page.
- Old Selenium 3 calls (22 scripts, kept alive by our shim); unguarded date parsing; fixed sleeps of 10-95 s.
- wireBids (marked working) scrapes the whole site from page 2 on (empty search), the filter hides it.

The engine fixes these once: fields always read inside the card, "already seen" checked first,
single page handled, waits instead of sleeps, every field optional with a default, page limit.

## 4. Design

**Where it plugs in:** `worker_core/scraper_adapter.execute_scrape_unit_with_adapter`.
If `site_configs/<folder>/<ScriptName stem>.toml` exists, run the engine; else run the old
script. The engine returns the same `(raw_count, DataFrame)`; filters, batching to the master,
images, failure screenshots, heartbeats, Temporal and the DB stay unchanged.

**Settings format: TOML** (built into Python 3.14, allows comments, no new package).

```
site_configs/
  platforms/lot_tile.toml           # shared template for a family
  keyword/<script>.toml             # keyword + cloud (same as Scripts/ today)
  alldata/<script>.toml             # All Data (same as AllDataScript/ today)
site_engine/                        # the engine code (worker_core/site_engine/)
```

Draft settings file:

```toml
extends = "platforms/lot_tile"                  # optional family template
start_url = "https://site.com/search?q={keyword}"   # or search.box below
[search]                                         # keyword only
box = "css:input#search"; submit = "enter"        # or a button locator
[page]
popups = ["css:button.cookie-accept"]             # clicked if present
no_results = "text:No lots found"
items = "css:div.card.lot-tile"
[fields]                                          # read INSIDE each card
Item_Name = "css:h5 a"
URL = "css:h5 a @href"
Img_URL = "css:img @src"
Lot_No = { from = "URL", regex = "lot/(\\d+)" }
Auction_Type = { value = "For Auction" }
[paging]
type = "next_click"          # next_click | url_param | page_links | load_more | scroll | none
next = "css:a[rel=next]"; max_pages = 50
[detail]                     # optional, only for rows that pass the filter
Location = "css:.location"; AuctionDate = "css:.end-date"
[legacy]                     # keep each site's business behaviour
filter_columns = ["Item_Name"]; images = true; columns = ["Lot_No", "Item_Name", ...]
```

Python hook per site only for odd cases (relative dates like "Ends in 3h", image from a style
attribute, two-hop pages).

## 5. Parity rules (keep business results the same)

Keep: output columns, `Auction_Type`/`Auctioneer` constants, filter columns per site (101 keyword
scripts filter on Item_Name only), detail-page fields, images for keyword only (All Data never saved images).
Fix: crashes, first-card copies, single-page and page-1-only bugs (these lose or corrupt data).
To decide with the business: dealer sites that put a price into AuctionDate; sites registered
under another site's script (kaufman=jeffmartin, rowell=roller, theauctionteam=teamauctions).

## 6. Plan

1. **Proof of concept (~1 day):** engine + 3 sites: auctionresource (works today: output must match),
   one lot-tile site (biggest family), wisconsinsurplus (`/Public` family). Test on the laptop with the health check.
2. **Families first:** lot-tile, `/Public`, AuctionWorx, `items/page/N`, BidWrangler, then singles by past data size.
3. **All Data:** reuse the keyword settings with search off; also covers the 25 All Data sites with no script.
4. Retire each old script once its site's new output matches (kept in git history).

Blocked sites (bidSpotter: CloudFront 403) can't be fixed by settings.
