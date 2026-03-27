# depop-autolist

AI-powered Depop listing automation. AirDrop photos from your iPhone → Claude Vision analyzes them → searches Depop for comparable pricing → Selenium posts the listings automatically.

**Status:** Active development | Open-source (publish to github.com/bridget-dipalermo when ready) | Solo project

---

## What It Does

1. Watches a folder for new iPhone photos (HEIC or JPEG)
2. Converts HEIC to JPEG
3. Groups photos into per-item batches
4. Calls Claude Vision to generate title, description, category, price, and picks the best cover photo
5. Searches Depop for similar active listings to get market pricing and keywords
6. Calls Claude again to optimize: psychology-priced price, keyword-mirrored title, hashtags, bundle offer
7. Logs into Depop via magic link email auth
8. Fills and submits the listing form using Selenium
9. Periodically refreshes stale listings to keep them visible in search
10. Scrapes shop analytics, tracks likes/days-to-sell, generates insights to improve future listings

---

## Tech Stack

| Layer | Tech |
|-------|------|
| Language | Python 3.11+ |
| CLI | Click 8.1 |
| AI Analysis | Anthropic Claude API (Vision) — `claude-haiku-4-5-20251001` |
| Browser automation | Selenium 4 + webdriver-manager |
| File watching | watchdog |
| Image processing | Pillow + pillow-heif (HEIC support) |
| State tracking | SQLite3 (built-in) |
| Config | python-dotenv |

---

## Prerequisites

Before running:
- Python 3.11+
- Chrome or Chromium installed (Selenium drives it)
- A Depop account
- Gmail with IMAP enabled (Settings → See all settings → Forwarding and POP/IMAP → Enable IMAP)
- A Gmail App Password (not your regular password — create one at myaccount.google.com/apppasswords)
- An Anthropic API key

---

## Installation

```bash
cd depop-autolist
pip install -e .
```

This installs the `depop-autolist` CLI command.

---

## Configuration

Copy `.env.example` to `.env` and fill in all values:

```bash
cp .env.example .env
```

**Required:**
```env
WATCH_DIR=/path/to/your/photos
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
DEPOP_EMAIL=you@gmail.com
DEPOP_USERNAME=your_handle
```

**Optional (with defaults):**
```env
CLAUDE_MODEL=claude-haiku-4-5-20251001
CONVERTED_DIR=./data/converted
CHROME_PROFILE_DIR=./data/chrome_profile
STATE_DB_PATH=./data/state.db
ANALYTICS_PATH=./data/analytics.json
INSIGHTS_PATH=./data/insights.json

GROUPING_STRATEGY=sequential        # sequential (recommended) or burst
PHOTOS_PER_ITEM_MIN=2
PHOTOS_PER_ITEM_MAX=6
GROUPING_GAP_SECONDS=90

PRICE_FLOOR=10
SEARCH_RESULT_COUNT=15              # competitor listings to scrape

PEAK_POSTING_ENABLED=false          # only post during peak hours (opt-in)
PEAK_POSTING_HOURS=18,19,20,21,22   # 6–10pm
POST_TIMEZONE=America/New_York

REFRESH_AFTER_DAYS=7                # auto-refresh unsold listings after N days
REFRESH_MAX_COUNT=3                 # max refreshes per listing

AUTO_SUBMIT=true
MAGIC_LINK_TIMEOUT_SECONDS=120
ANALYTICS_INTERVAL_HOURS=24
DAEMON_POLL_SECONDS=30
```

---

## Key Commands

```bash
# Dry run: analyze photos with AI but don't post
depop-autolist analyze

# Scan watch folder + analyze + search + optimize + post
depop-autolist run --scan

# Post already-analyzed listings (skip scanning)
depop-autolist run

# Manually refresh stale listings in Depop search
depop-autolist refresh

# Run as a background daemon: watch, post, refresh, analytics — all automatic
depop-autolist daemon

# Scrape shop analytics + update listing stats + generate insights
depop-autolist analytics

# Show state DB summary (listing counts by status)
depop-autolist status
```

---

## Daily Workflow

```
1. AirDrop photos to WATCH_DIR
2. depop-autolist run --scan
   → converts HEIC → JPEG
   → groups photos into items
   → analyzes with Claude Vision (+ applies insights if available)
   → searches Depop for comparable listings
   → optimizes: price, title, hashtags, description
   → logs into Depop (fetches magic link from Gmail)
   → posts each listing (best photo first)
3. depop-autolist status   # confirm everything posted
```

If `AUTO_SUBMIT=false`, the tool pauses before submitting each listing so you can review.

---

## Project Structure

```
depop-autolist/
├── depop_autolist/         # Main Python package
│   ├── cli.py              # CLI entry point (all commands)
│   ├── analyzer.py         # Claude Vision photo analysis
│   ├── optimizer.py        # Claude call #2: price/title/hashtag optimization
│   ├── insights.py         # Analytics feedback loop: performance → future listing tips
│   ├── scheduler.py        # Peak time posting logic
│   ├── converter.py        # HEIC → JPEG conversion
│   ├── grouper.py          # Photo grouping strategies
│   ├── state.py            # SQLite state management
│   ├── watcher.py          # File system watching (watchdog)
│   ├── report.py           # Console output formatting
│   └── browser/            # Selenium Depop automation
│       ├── driver.py       # ChromeDriver setup
│       ├── auth.py         # Magic link login
│       ├── poster.py       # Form filling & submission
│       ├── searcher.py     # Search results scraper
│       ├── refresher.py    # Stale listing refresh
│       └── analytics.py   # Shop metrics scraping
├── skills/
│   ├── depop-form/         # Form-posting skill (selectors, patterns, field values)
│   └── depop-search/       # Search & optimization skill (scrape flow, prompt docs)
├── data/                   # Runtime data (auto-created, git-ignored)
│   ├── converted/          # Converted JPEG staging area
│   ├── chrome_profile/     # Persistent Chrome session (stays logged in)
│   ├── state.db            # SQLite job tracker
│   ├── analytics.json      # Analytics history
│   ├── insights.json       # AI-generated shop performance insights
│   └── screenshots/        # Debug screenshots from poster
├── tests/                  # Test directory (empty — planned)
├── config.py               # Config loader, exports `cfg` singleton
├── pyproject.toml          # Package manifest + dependencies
├── .env.example            # Config template
└── .env                    # Your config (never commit this)
```

---

## Skills

> **IMPORTANT:** Any agent filling the Depop listing form must read `skills/depop-form/skill.md` first. Any agent touching search/optimization must read `skills/depop-search/skill.md`.

| Skill | What it covers |
|-------|---------------|
| `skills/depop-form/` | Verified DOM selectors, all dropdown values, combobox patterns, failure recovery |
| `skills/depop-search/` | Search scrape flow, selector update procedure, optimization prompt reference |

---

## Architecture

The pipeline is linear and resumable:

```
Photos → Converter → Grouper → Analyzer → Searcher → Optimizer → StateDB → Auth → Poster
                                                                              ↑
                                                               Insights injected here
```

Key design decisions:
- **Resumable via SQLite**: Every step persists before the next starts. Crashes mid-run resume cleanly.
- **Skill-driven**: Form interaction and search scraping logic lives in `skills/`, with verified selectors and documented failure modes.
- **Non-fatal optimization**: If search or optimization fails, original analysis values are used — posting always continues.
- **Feedback loop**: After 3+ sold listings, `insights.py` generates category-level tips that are injected into future `analyze_group()` calls.
- **Anti-detection Chrome**: `--disable-blink-features=AutomationControlled` + `navigator.webdriver` removed.
- **Persistent Chrome profile**: Saved to `data/chrome_profile/` — no re-login between runs.
- **Config singleton**: All modules import `from config import cfg`.

---

## Known Gotchas

**Gmail App Password** — Must be an App Password (not your Gmail password). Enable 2FA first, then generate at myaccount.google.com/apppasswords.

**HEIC photos** — `pillow-heif` must be installed. If conversion fails, check that `libheif` system library is available.

**Magic link timing** — Can take 10–60s. Default timeout is 120s; increase `MAGIC_LINK_TIMEOUT_SECONDS` if needed.

**Depop blocks Selenium** — If Depop shows a CAPTCHA or blocks the session, delete `data/chrome_profile/` to start fresh.

**Selector drift** — Depop deploys frontend updates that change CSS class names. If search scraping or form filling breaks, see the relevant skill's instructions for the selector update procedure.

---

## Planned Work

- [ ] Test coverage (currently empty `tests/`)
- [ ] Replace print statements with proper logging framework
- [ ] Web UI (currently CLI only)
- [ ] Support additional platforms (eBay, Poshmark, etc.)
