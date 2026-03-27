# depop-autolist

AI-powered Depop listing automation. Take photos on your iPhone → they sync to your Mac → Claude Vision analyzes them → searches Depop for comparable pricing → Selenium fills and submits the listing form automatically.

**The only thing you do: take the photos.**

---

## How It Works

1. You drop photos into an iCloud Drive folder on your iPhone
2. They sync to your Mac automatically
3. The daemon detects new photos and groups them into per-item batches
4. Claude Vision analyzes each batch: generates title, description, category, condition, size, price, and picks the best cover photo
5. Searches Depop for similar active listings to get real market pricing and keywords
6. Claude optimizes: psychology-priced price, keyword-rich title, hashtags, bundle offer
7. Logs into Depop via magic link email (fetched automatically from Gmail)
8. Fills and submits the listing form using Selenium — category, brand, condition, size, color, price, shipping
9. Periodically refreshes stale listings to keep them visible in search
10. Scrapes shop analytics, tracks likes/days-to-sell, generates insights to improve future listings

---

## Prerequisites

Before setting up:

- **Mac** with Python 3.11+ and Chrome installed
- **iPhone** with iCloud Drive enabled (Settings → your name → iCloud → iCloud Drive → on)
- **Depop account**
- **Gmail account** *(optional)* — only needed if your Depop session expires and you need to re-authenticate via magic link. If set up: enable IMAP (Settings → See all settings → Forwarding and POP/IMAP) and generate an App Password at [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords). If not set up, you'll be prompted to log in manually in the browser when needed.
- **Anthropic API key** — get one at [console.anthropic.com](https://console.anthropic.com)

---

## Installation

```bash
git clone https://github.com/bridget-dipalermo/depopautomation.git
cd depopautomation
pip install -e .
```

---

## One-Time Setup

### 1. Create your iCloud watch folder

On your Mac, run:

```bash
mkdir -p ~/Library/Mobile\ Documents/com~apple~CloudDocs/Depop
```

This creates a **Depop** folder in your iCloud Drive. It will appear in the Files app on your iPhone.

### 2. Configure your environment

```bash
cp .env.example .env
```

Open `.env` and fill in:

```env
# iCloud folder created above — photos dropped here get auto-posted
WATCH_DIR=/Users/YOUR_USERNAME/Library/Mobile Documents/com~apple~CloudDocs/Depop

# Get from console.anthropic.com
ANTHROPIC_API_KEY=sk-ant-...

# Gmail credentials — optional, only needed if your session expires
# Without these, you'll be prompted to log in manually in the browser
GMAIL_ADDRESS=you@gmail.com
GMAIL_APP_PASSWORD=xxxx xxxx xxxx xxxx

# Your Depop account
DEPOP_EMAIL=you@gmail.com
DEPOP_USERNAME=your_depop_handle
```

Replace `YOUR_USERNAME` with your Mac username (run `whoami` in terminal if unsure).

### 3. Start the daemon

```bash
depop-autolist daemon
```

Leave this running in a terminal window. It watches the iCloud folder, posts new listings automatically, refreshes stale ones, and runs analytics — all in the background.

---

## Daily Workflow

**This is all you do:**

1. Take photos of your item on your iPhone (2–6 photos per item, front/back/detail)
2. Open the **Files** app on your iPhone
3. Navigate to **iCloud Drive → Depop**
4. Tap **···** → **Import** and select your photos (or long-press a photo in your camera roll → Share → Save to Files → iCloud Drive → Depop)
5. That's it — the daemon handles everything else

**What happens automatically after you drop photos:**
```
New photos detected
  → Convert HEIC to JPEG
  → Group into per-item batches (2–6 photos each)
  → Analyze with Claude Vision (title, description, category, size, price...)
  → Search Depop for comparable listings (market pricing + keywords)
  → Optimize listing (psychology price, keyword title, 5 hashtags)
  → Log into Depop via magic link from Gmail
  → Fill and submit the listing form
  → Confirm posted ✓
```

### Checking status

```bash
depop-autolist status
```

Shows all listings and their current state (analyzed, posted, failed, etc.).

---

## Photo Tips

- **Group photos by item** before saving to the iCloud folder — drop all photos for one item, then all photos for the next
- **2–6 photos per item**: front, back, label, any details or flaws
- **Good lighting** helps Claude Vision identify the item accurately
- HEIC (iPhone default) and JPEG both work fine

---

## Other Commands

```bash
# Dry run — analyze photos with AI but don't post (good for testing)
depop-autolist analyze

# Manually post any analyzed listings that haven't been posted yet
depop-autolist run

# Scan + analyze + post in one shot (without daemon)
depop-autolist run --scan

# Manually refresh stale listings in Depop search
depop-autolist refresh

# Scrape shop analytics + generate insights for future listings
depop-autolist analytics
```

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
│   ├── watcher.py          # File system watching (watchdog)
│   ├── report.py           # Console output formatting
│   └── browser/            # Selenium Depop automation
│       ├── driver.py       # ChromeDriver setup
│       ├── auth.py         # Magic link login
│       ├── poster.py       # Form filling & submission
│       ├── searcher.py     # Search results scraper
│       ├── refresher.py    # Stale listing refresh
│       └── analytics.py    # Shop metrics scraping
├── skills/
│   ├── depop-form/         # Verified DOM selectors, field values, interaction patterns
│   └── depop-search/       # Search scrape flow, optimization prompt reference
├── config.py               # Config loader, exports `cfg` singleton
├── pyproject.toml          # Package manifest + dependencies
├── .env.example            # Config template
└── .env                    # Your config (never committed)
```

---

## Architecture

```
Photos → Converter → Grouper → Analyzer → Searcher → Optimizer → StateDB → Auth → Poster
                                                                          ↑
                                                           Insights injected here
```

- **Resumable via SQLite** — every step persists before the next starts; crashes mid-run resume cleanly
- **Non-fatal optimization** — if search or optimization fails, original analysis values are used
- **Feedback loop** — after 3+ sold listings, insights are generated and injected into future listings
- **Persistent Chrome profile** — saved to `data/chrome_profile/`, stays logged in between runs
- **Anti-detection** — `--disable-blink-features=AutomationControlled` + `navigator.webdriver` removed

---

## Troubleshooting

**"No listings ready to post"** — photos may still be syncing from iCloud, or they're already in a non-pending state. Run `depop-autolist status` to see what's happening.

**Listing goes to Drafts** — usually means a required field (size or condition) wasn't filled. The poster retries automatically; if it still fails, check `data/screenshots/` for a `_submit_error.png` screenshot.

**Chrome blocked / CAPTCHA** — Depop occasionally blocks automation sessions. Delete `data/chrome_profile/` and run again to start a fresh session.

**Magic link not arriving** — check that Gmail IMAP is enabled and your App Password is correct (not your regular Gmail password). Increase `MAGIC_LINK_TIMEOUT_SECONDS` in `.env` if it's timing out.

**Photos not being detected** — make sure iCloud sync is active on your Mac (look for the iCloud icon in your menu bar). Large HEIC files can take a minute to sync.

**Selector errors after Depop update** — Depop occasionally changes their frontend. See `skills/depop-form/skill.md` for how to update selectors.
