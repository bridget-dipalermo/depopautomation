# browser/ — Selenium Depop Automation

All Selenium-based browser automation lives here. Handles everything that requires a real browser: logging in, searching, posting listings, refreshing stale listings, and scraping analytics.

## Module Overview

| File | Role |
|------|------|
| `driver.py` | Creates and configures the ChromeDriver instance |
| `auth.py` | Handles Depop magic link login |
| `poster.py` | Fills and submits the Depop listing form |
| `searcher.py` | Scrapes Depop search results for market data |
| `refresher.py` | Bumps stale listings back to the top of search results |
| `analytics.py` | Scrapes shop metrics and per-listing likes |

> **Posting listings:** `poster.py` contains the current, working implementation. The canonical reference copy (with full documentation) is `skills/depop-form/scripts/poster.py`. Both are kept in sync — if you update one, update the other. Read `skills/depop-form/skill.md` before making any changes to form interaction logic.

---

## driver.py

`make_driver(profile_dir) → webdriver.Chrome`

Creates a Chrome instance with:
- Persistent profile loaded from `cfg.chrome_profile_dir` (stays logged in between runs)
- `--disable-blink-features=AutomationControlled` to avoid Selenium fingerprinting
- `navigator.webdriver` removed via JS injection

Reuse the driver across all operations in a single run.

---

## auth.py

`ensure_logged_in(driver, depop_email, gmail_address, gmail_app_password, timeout) → None`

Checks if already logged in. If not:
1. Navigates to Depop login page
2. Enters `cfg.depop_email` and requests a magic link
3. Connects to Gmail via IMAP using `cfg.gmail_address` + `cfg.gmail_app_password`
4. Extracts the magic link URL and navigates to it
5. Waits for login confirmation

**Gotcha:** Requires a Gmail App Password (not your regular password). Generate one at myaccount.google.com/apppasswords.

---

## poster.py

`post_listing(driver, listing, auto_submit, screenshot_dir) → str`

Fills and submits the Depop listing creation form. Returns the listing URL on success.

Form fill order: photos → description → category → brand → condition → color → price → package size → submit

Key implementation details:
- File input is hidden by CSS — JS makes it interactable before `send_keys`
- Upload confirmed by waiting for `img[alt='Cover photo']` (stable selector)
- React-controlled inputs require native setter + `dispatchEvent` (see `_react_set_value`)
- All dropdowns use custom combobox components (see `skills/depop-form/instructions/combobox_pattern.md`)
- Submit verified by waiting for URL to change away from `/products/create`

See `skills/depop-form/skill.md` for full field reference and failure recovery.

---

## searcher.py

`search_similar(driver, title, category, max_results) → MarketData`

Searches `depop.com/search/?q=<first 4 words of title>` and scrapes the top N active listings.

Returns `MarketData` with:
- `results`: list of `SearchResult(title, price)`
- `price_summary()`: min/median/max/cheapest_3_avg
- `titles`: list of scraped titles (for keyword analysis)

Non-fatal — returns empty `MarketData` if search fails. Selectors may need updating after Depop frontend deployments; see `skills/depop-search/instructions/search_flow.md`.

---

## refresher.py

`refresh_stale_listings(driver, state, refresh_after_days, max_refreshes) → None`

Finds posted listings older than `refresh_after_days` that haven't hit `max_refreshes` and clicks the Depop refresh button on each. Updates `refresh_count` and `last_refreshed_at` in state DB.

Also exposed as `refresh_listing(driver, url) → bool` for single-item use.

**Note:** The refresh button selector (`button[data-testid='refresh-listing']`) may need verification against the live DOM.

---

## analytics.py

`scrape_shop(driver, username) → dict`
`save_snapshot(analytics_path, snapshot) → None`
`update_listing_stats(state, snapshot) → None`

`scrape_shop` navigates to `depop.com/@{username}` and scrapes:
- Profile stats (sold count, followers)
- Per-listing: title, price, URL, likes count

`update_listing_stats` cross-references the scraped listings with the state DB (by URL, then title) and updates `likes` and `days_to_sell` on matched rows.

Results are appended to `cfg.analytics_path` as timestamped JSON snapshots.
