# depop_autolist/ — Main Package

Core pipeline logic. Each module has a single responsibility; they communicate through `StateDB` and the `cfg` singleton.

## Module Overview

| File | Role | Key exports |
|------|------|-------------|
| `cli.py` | CLI entry point | `run`, `analyze`, `refresh`, `daemon`, `analytics`, `status` commands |
| `analyzer.py` | Claude Vision analysis | `analyze_group(photos, ..., insights_context) → ListingData` |
| `optimizer.py` | Claude call #2 — market-informed optimization | `optimize_listing(..., market) → dict` |
| `insights.py` | Analytics feedback loop | `generate_insights(state, ...) → dict`, `build_insights_context(path) → str` |
| `scheduler.py` | Peak time posting logic | `is_peak_time(hours, tz) → bool`, `format_next_window(hours, tz) → str` |
| `converter.py` | HEIC → JPEG conversion | `convert_all(photos, dest) → [Path]` |
| `grouper.py` | Photo grouping | `group_photos(paths, strategy, ...) → [PhotoGroup]` |
| `state.py` | SQLite state management | `StateDB` class |
| `watcher.py` | File system watch | `PhotoWatcher(watch_dir, queue)` |
| `report.py` | Console output | `print_report(analytics_path)`, `print_state_report(rows)` |

---

## Data Flow

```
cli.py
  ├── converter.convert_all()             → list of JPEG paths
  ├── grouper.group_photos()              → list of PhotoGroup
  ├── analyzer.analyze_group()            → ListingData (saved to StateDB)
  │     └── insights.build_insights_context() injected into prompt
  ├── [in _post_pending, with driver]
  │   ├── browser.searcher.search_similar()   → MarketData
  │   ├── optimizer.optimize_listing()        → optimized title/desc/price/hashtags
  │   └── browser.poster.post_listing()       → marks StateDB row as posted
  └── [periodic, in daemon/analytics]
      ├── browser.analytics.scrape_shop()     → snapshot
      ├── browser.analytics.update_listing_stats() → updates likes in StateDB
      └── insights.generate_insights()        → writes data/insights.json
```

---

## Key Data Structures

### `PhotoGroup` (grouper.py)
```python
@dataclass
class PhotoGroup:
    photos: list[Path]   # JPEG files for one item
    group_id: str        # derived from first filename stem
```

### `ListingData` (analyzer.py)
```python
@dataclass
class ListingData:
    title: str
    brand: str | None
    category: str
    color: str
    size: str
    condition: str
    description: str
    price_usd: int
    confidence: float        # 0.0–1.0
    raw_response: str
    cover_photo_index: int   # index of best photo (0-based) — goes first on upload
    hashtags: list[str]      # populated by optimizer, empty after initial analysis
```

### `MarketData` (browser/searcher.py)
```python
@dataclass
class MarketData:
    query: str
    results: list[SearchResult]   # scraped active listings

    def price_summary() -> dict   # min/median/max/cheapest_3_avg
    def prices -> list[float]
    def titles -> list[str]
```

### StateDB (state.py)

SQLite `listings` table. Status lifecycle:
```
pending → analyzed → posted
           ↓
         failed / skipped
```

Full column set:
```
group_id, photo_paths, status, title, brand, category, color, size,
condition, description, price_usd, confidence, listing_data,
cover_photo_index, hashtags, market_data, optimized_at,
depop_url, refresh_count, last_refreshed_at,
views, likes, days_to_sell,
created_at, analyzed_at, posted_at, error
```

Key methods:
- `upsert_group(group)` — idempotent insert
- `set_analyzed(group_id, data)` — persists ListingData
- `set_optimized(group_id, title, description, price_usd, hashtags, market_data)`
- `set_posted(group_id, url)` / `set_failed(group_id, error)` / `set_skipped(group_id)`
- `set_refreshed(group_id)` — increments refresh_count
- `set_listing_stats(group_id, views, likes)`
- `get_by_status(*statuses)` — used by `_post_pending` and `refresh`
- `get_stale_posted(min_days, max_refreshes)` — used by refresher
- `get_all()` — used by `status` command

Schema migration is additive — `ALTER TABLE ADD COLUMN IF NOT EXISTS` runs at startup so existing DBs are updated automatically.

---

## Configuration

All modules import config via:
```python
from config import cfg
```

`cfg` is a `Config` dataclass loaded once at startup from `.env`. Never read `os.environ` directly — always use `cfg`.

---

## Grouping Strategies

**`sequential`** (recommended): Takes the next N photos where N is between `PHOTOS_PER_ITEM_MIN` and `PHOTOS_PER_ITEM_MAX`. Predictable for AirDropped batches.

**`burst`**: Groups photos whose timestamps are within `GROUPING_GAP_SECONDS` of each other. Requires EXIF `DateTimeOriginal` metadata.

---

## Claude Vision Analysis (analyzer.py)

- Sends all photos for a group in a single API call
- Returns: title, brand, category, color, size, condition, description, price, confidence, `cover_photo_index`
- `cover_photo_index`: Claude picks the photo index that best shows the full item front-on — this photo is moved to position 0 on upload (Depop cover photo)
- `insights_context`: if `data/insights.json` exists with ≥3 sold items, performance tips are appended to the prompt

---

## Optimization (optimizer.py)

Second Claude call, runs in `_post_pending()` just before posting:
- Input: initial `ListingData` fields + `MarketData` from Depop search
- Output: psychology-priced `price_usd`, keyword-mirrored `title`, `description` with measurements + bundle offer + 5 hashtags
- Non-fatal: if it fails, original analysis values are used

---

## Insights Feedback Loop (insights.py)

- Requires ≥3 sold listings with `days_to_sell` populated
- Generates category-level tips: top categories, pricing notes, title keywords, description advice
- Saved to `data/insights.json`, injected into future `analyze_group()` calls via `build_insights_context()`
- Runs automatically after each `analytics` scrape

---

## Peak Time Scheduling (scheduler.py)

- Controlled by `PEAK_POSTING_ENABLED` (default: false)
- When enabled: `run` command exits with next window info if outside peak hours; `daemon` queues listings and posts when window opens
- Peak windows checked every daemon poll cycle

---

## Watcher (watcher.py)

Uses `watchdog` with polling observer (works on macOS AirDrop targets). Puts new `.jpg`, `.jpeg`, `.heic` files onto a queue for the daemon to process.
