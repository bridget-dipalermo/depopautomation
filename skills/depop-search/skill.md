# depop-search skill

Searches Depop for similar active listings to inform pricing, keyword optimization, and hashtag selection. Runs automatically before every post.

## What this skill does

1. Searches `depop.com/search/?q=<title keywords>` using Selenium
2. Scrapes prices and titles from the top 15 active results
3. Passes market data to a second Claude call (`optimizer.py`) which returns:
   - Psychology-priced price (just under median competitor price)
   - Keyword-mirrored title
   - Enhanced description with measurements + bundle offer
   - 5 optimized hashtags appended to description

## When it runs

In `_post_pending()` in `cli.py`, before each listing is posted. The driver is already open at this point so no extra browser overhead.

## Key files

| File | Purpose |
|------|---------|
| `skills/depop-search/scripts/searcher.py` | Canonical scraper implementation |
| `depop_autolist/browser/searcher.py` | Live copy used by the automation |
| `depop_autolist/optimizer.py` | Second Claude call for optimization |
| `skills/depop-search/instructions/search_flow.md` | Selector update procedure |
| `skills/depop-search/instructions/optimization_prompt.md` | Optimization prompt reference |

## Inputs

- `driver` — Selenium WebDriver instance (already open from auth step)
- `title` — AI-generated title from initial photo analysis
- `category` — item category (tops, dresses, etc.)
- `max_results` — number of results to scrape (default: 15, config: `SEARCH_RESULT_COUNT`)

## Outputs (stored in state DB)

| Column | Content |
|--------|---------|
| `market_data` | JSON: query, price summary |
| `hashtags` | JSON array of 5 hashtag strings |
| `optimized_at` | Timestamp of optimization |
| `title` | Updated (keyword-optimized) |
| `description` | Updated (with hashtags + bundle offer) |
| `price_usd` | Updated (psychology-priced) |

## Failure behavior

Both `search_similar()` and `optimize_listing()` are non-fatal — if either fails, the original analysis values are used and the listing still posts.

## If scraping breaks

Depop deploys frontend updates that change CSS class names. Read `instructions/search_flow.md` for the selector update procedure.
