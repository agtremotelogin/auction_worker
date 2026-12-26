# Site settings (site engine)

Each auction site can be described by a small **settings file** instead of a Python script.
One shared engine (`site_engine/`) reads the file, opens the site, and returns the same table
the old scripts returned. You don't have to write Selenium code for a site.

## How the worker picks engine or script

For every scrape unit the worker looks for a settings file that matches the script name from the DB
(`SiteMaster.ScriptName` / `allDataScriptName`):

| DB script folder | Settings folder           | Example                                              |
|------------------|---------------------------|------------------------------------------------------|
| `Scripts/`       | `site_configs/keyword/`   | `Scripts/twinportsbid.py` → `keyword/twinportsbid.toml` |
| `AllDataScript/` | `site_configs/alldata/`   | `AllDataScript/foo.py` → `alldata/foo.toml`          |

- If a file exists and `enabled` is not `false`, the **engine** runs the site.
- If there's no file, the **old script** runs, as before.
- The Cloud pipeline uses `Scripts/`, so it shares the `keyword/` settings.
- Sub-link units (multi-auction links) always use the old script.
- Emergency switch: set `SITE_ENGINE_ENABLED=false` in the worker `.env` to send every site back to the old scripts.
- To turn off one site only, put `enabled = false` in its file.

The DB is not changed. The file name is the only link.

## Smallest working example

```toml
# Example Auctions. Replaces Scripts/example.py.
start_url = "https://example.com/"

[search]
box = "css:input#q"              # the search box; Enter submits it

[page]
items = "css:div.card"           # one element per lot on the results page
no_results = "text:Nothing found"

[fields]
URL       = { find = "css:a @href", required = true }
Item_Name = { find = "css:h3", required = true }
Lot_No    = { from = "URL", regex = 'lot/(\d+)' }
Auction_Type = { value = "For Auction" }
Auctioneer   = { value = "example" }

[paging]
type = "next_click"
next = "link:Next"
```

## Locators (how to point at an element)

| Write                         | Meaning                                                              |
|-------------------------------|----------------------------------------------------------------------|
| `css:div.card` or `div.card`  | CSS selector (CSS is the default)                                    |
| `xpath://span[@class='x']`    | XPath. Inside a card it is searched **within that card** only        |
| `text:No Data Available`      | any element whose text contains this                                 |
| `link:Next`                   | a link with exactly this text                                        |
| `partial:Next`                | a link whose text contains this                                      |
| `... @href`                   | read the attribute instead of the text (`css:img @src`)              |
| `["css:a", "css:b"]`          | a list = try in order; the first that gives a value wins             |

## The sections

**Top level**
- `start_url`: first page opened. It may use `{base_url}`; if it contains `{keyword}`, no `[search]` is needed.
- `base_url`: optional; fills `{base_url}` in URLs (used with platform templates).
- `extends = "platforms/maxanet"`: start from a shared platform template and override only what differs.
- `enabled`, `notes`, `site` (name for logs; default = file name).

**`[search]`** (keyword only; All Data files must not search)
- `box`: search input. `submit`: button to click; leave it out to press Enter. `open`: a button to click first when the box is hidden until clicked.
- or `url = "https://site/search?q={keyword}"` to search by address.

**`[page]`**
- `items` (required): one element per lot card.
- `no_results`: a marker (or a list) that means "zero results" (an empty result, not an error).
  The engine still waits up to 5 s for lots, because some sites show this text while results load.
- `popups`: buttons to close if they appear (cookie banners, "Got it!").
- `popup_frames`: frames that may hold one of those popups (e.g. a newsletter sign-up box drawn in an iframe); the `popups` buttons are looked for inside them too.
- `wait_seconds` (20), `settle_seconds` (1), `scroll_cards` (false, for lazy pages).

**`[fields]`** read from each card. Allowed names are the output columns:
`Lot_No, Item_Name, Description, Location, Auction_Type, AuctionDate, Auctioneer, URL, Img_URL, imageName`.
Names starting with `_` are helpers that are not saved.

| Key           | Meaning                                                                 |
|---------------|-------------------------------------------------------------------------|
| `find`        | locator to read                                                         |
| `from`        | copy another field, or the first of a list that has a value (read before this one) |
| `value`       | fixed text                                                              |
| `regex`       | keep group 1 (or the whole match)                                       |
| `hook`        | named function: `countdown_to_date`, `month_day_to_date`, `weekday_to_date`, `unix_time_to_date`, `first_line`, `digits` |
| `date`        | input date formats, e.g. `["%b %d %Y"]`; the output is `%m/%d/%Y`        |
| `default`     | value used when nothing is found                                        |
| `required`    | `true` = a card without it is skipped and reported                      |

The steps run in this order: whitespace cleanup, then `regex`, then `hook`, then `date`, then `default`.

`URL` is required in every file. It identifies the lot and removes duplicate lots.

**`[paging]`** `type` is one of:
- `none`: one page only.
- `next_click` + `next`: click "Next" until it's gone or disabled.
- `url_param` + `url`: an address with `{page}` (also `{results_url}`, `{start_url}`, `{keyword}`); `first_page` sets the first number.
- `page_links` + `next`: click numbered page links.
- `load_more` + `button`: click "Load more" on the same page.
- `scroll`: infinite scroll.
- `max_pages` (50) is a safety limit. Paging also stops when 2 pages in a row show no new lot
  (some sites repeat the same lots on every page).

**`[detail]`** opens each lot page (only for lots that pass the keyword pre-filter):
- `fields`: same rules as above. They may use card fields in `from`. A value found here replaces
  the card's value; an empty one keeps the card's value.
- `wait_for`: element that shows the page is ready. `before`: things to click first (tabs).

**`[output]`** usually not needed. The defaults follow the old scripts:
- keyword: `prefilter = ["Item_Name"]`, `images = true`
- All Data: `skip_seen = true` (lots already in the DB are skipped), no images
- `quoted = ["Item_Name", "Description"]`: special characters are removed and the text is wrapped in `"..."`, like the old scripts did.

## Platform templates

Many sites run on the same auction software. Put the shared part in `platforms/<name>.toml`
and keep each site file tiny:

```toml
# Twin Ports Bid - Maxanet platform. Replaces Scripts/twinportsbid.py.
extends = "platforms/maxanet"
base_url = "https://bid.twinportsbid.com"

[fields]
Auctioneer = { value = "twinportsbid" }
```

## Commands (run from `auction-worker/`)

```bash
.venv/Scripts/python.exe -m site_engine check                                  # validate every file
.venv/Scripts/python.exe -m site_engine try keyword/twinportsbid --keyword Truck
.venv/Scripts/python.exe -m site_engine try keyword/twinportsbid --keyword Truck --pages 2 --details 5
.venv/Scripts/python.exe -m site_engine compare keyword/twinportsbid --keyword Truck   # engine vs old script
```

- `try` prints a short table and the run stats, and saves a CSV in `logs/site_engine/`.
- `compare` also runs the old script and shows the differences, matched by URL.
- On Linux, use `.venv/bin/python` instead of `.venv/Scripts/python.exe`.

## Adding a site (checklist)

1. Open the site in Chrome and find the search box, the lot card, the fields, and the Next button (DevTools → Copy selector).
2. If the site runs on a known platform, `extends` its template.
3. Write `site_configs/keyword/<ScriptName>.toml`. The file name must match the DB script name.
4. `check`, then `try`, then `compare` against the old script. Same URLs and fields = done.
5. Run `pytest tests/test_site_engine.py`; it checks that every real file is valid.

## Errors you will see

| Error                | Meaning                                                                     |
|----------------------|-----------------------------------------------------------------------------|
| `ConfigError`        | the file is wrong (unknown key, bad locator, missing URL field). Fix the file. |
| `SiteLayoutError`    | no cards, or every card misses a required field. The site changed, so update the selectors. |
| `SiteBlockedError`   | Cloudflare or a similar "verify you are human" page. We don't bypass it.  |
| `SiteDownError`      | the site is broken or offline (502/503, Cloudflare "526: Invalid SSL certificate"...). Nothing to fix here; it is tried again next run. |
