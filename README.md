# depop-autolist

AI-powered Depop listing automation. AirDrop photos from your iPhone → Claude Vision analyzes them → searches Depop for comparable pricing → Selenium posts the listings automatically.

## How It Works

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

## Prerequisites

- Python 3.11+
- Chrome or Chromium installed
- A Depop account
- Gmail with IMAP enabled (Settings → See all settings → Forwarding and POP/IMAP → Enable IMAP)
- A Gmail App Password (not your regular password — create one at myaccount.google.com/apppasswords)
- An Anthropic API key

## Installation

```bash
git clone https://github.com/bridget-dipalermo/depopautomation.git
cd depopautomation
pip install -e .
```

## Configuration

```bash
cp .env.example .env
```

Fill in the required values:

```env
WATCH_DIR=/path/to/your/photos
ANTHROPIC_API_KEY=sk-ant-...
GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx
DEPOP_EMAIL=you@gmail.com
DEPOP_USERNAME=your_handle
```

## Usage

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

## Daily Workflow

```
1. AirDrop photos to WATCH_DIR
2. depop-autolist run --scan
   → converts HEIC → JPEG
   → groups photos into items
   → analyzes with Claude Vision
   → searches Depop for comparable listings
   → optimizes: price, title, hashtags, description
   → logs into Depop (fetches magic link from Gmail)
   → posts each listing
3. depop-autolist status   # confirm everything posted
```

## Project Structure

```
depop-autolist/
├── depop_autolist/         # Main Python package
│   ├── cli.py              # CLI entry point (all commands)
│   ├── analyzer.py         # Claude Vision photo analysis
│   ├── optimizer.py        # Claude call #2: price/title/hashtag optimization
│   ├── insights.py         # Analytics feedback loop
│   ├── scheduler.py        # Peak time posting logic
│   ├── converter.py        # HEIC → JPEG conversion
│   ├── grouper.py          # Photo grouping strategies
│   ├── state.py            # SQLite state management
│   ├── watcher.py          # File system watching
│   ├── report.py           # Console output formatting
│   └── browser/            # Selenium Depop automation
│       ├── driver.py       # ChromeDriver setup
│       ├── auth.py         # Magic link login
│       ├── poster.py       # Form filling & submission
│       ├── searcher.py     # Search results scraper
│       ├── refresher.py    # Stale listing refresh
│       └── analytics.py    # Shop metrics scraping
├── skills/
│   ├── depop-form/         # Form-posting skill (selectors, patterns, field values)
│   └── depop-search/       # Search & optimization skill
├── config.py               # Config loader
├── pyproject.toml          # Package manifest + dependencies
└── .env.example            # Config template
```

## Architecture

```
Photos → Converter → Grouper → Analyzer → Searcher → Optimizer → StateDB → Auth → Poster
                                                                          ↑
                                                           Insights injected here
```

- **Resumable via SQLite** — every step persists before the next starts; crashes mid-run resume cleanly
- **Non-fatal optimization** — if search or optimization fails, original analysis values are used
- **Feedback loop** — after 3+ sold listings, insights are generated and injected into future listings
- **Persistent Chrome profile** — saved to `data/chrome_profile/`, no re-login between runs
