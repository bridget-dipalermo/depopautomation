"""
CLI entry points for depop-autolist.

Commands:
  run        — process watch folder, post all pending listings
  daemon     — watch folder continuously + periodic analytics
  analyze    — dry run: analyze photos with AI, no posting
  analytics  — scrape and print shop analytics
  status     — show state DB
"""

import json
import queue
import re
import sys
import time
from pathlib import Path

import click

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import cfg
from depop_autolist.converter import convert_all
from depop_autolist.grouper import group_photos
from depop_autolist.analyzer import analyze_group
from depop_autolist.state import StateDB, STATUS_PENDING, STATUS_ANALYZED
from depop_autolist.watcher import PhotoWatcher
from depop_autolist.browser.driver import make_driver
from depop_autolist.browser.auth import ensure_logged_in
from depop_autolist.browser.poster import post_listing
from depop_autolist.browser.analytics import scrape_shop, save_snapshot, update_listing_stats
from depop_autolist.insights import generate_insights, build_insights_context
from depop_autolist.browser.searcher import search_similar
from depop_autolist.optimizer import optimize_listing
from depop_autolist.browser.refresher import refresh_stale_listings
from depop_autolist.scheduler import is_peak_time, format_next_window, seconds_until_next_peak
from depop_autolist.report import print_report, print_state_report


def _scan_folder(folder: Path) -> list[Path]:
    """Return all supported image files in folder."""
    exts = {".heic", ".heif", ".jpg", ".jpeg", ".png"}
    return [p for p in folder.iterdir() if p.suffix.lower() in exts and not p.name.startswith(".")]


def _process_photos(photos: list[Path], state: StateDB):
    """Convert → group → analyze → save to state DB."""
    if not photos:
        return

    print(f"Processing {len(photos)} photos...")
    jpegs = convert_all(photos, cfg.converted_dir)

    # Filter out photos already tracked in the DB to avoid regrouping them
    tracked_names = set()
    for row in state.get_all():
        for p in json.loads(row["photo_paths"]):
            tracked_names.add(Path(p).name)
    new_jpegs = [p for p in jpegs if p.name not in tracked_names]
    if len(new_jpegs) < len(jpegs):
        print(f"  Skipping {len(jpegs) - len(new_jpegs)} already-tracked photos.")
    jpegs = new_jpegs

    if not jpegs:
        print("  No new photos to process.")
        return

    groups = group_photos(
        jpegs,
        strategy=cfg.grouping_strategy,
        gap_seconds=cfg.grouping_gap_seconds,
        min_size=cfg.photos_per_item_min,
        max_size=cfg.photos_per_item_max,
    )
    print(f"Grouped into {len(groups)} item(s).")

    for group in groups:
        state.upsert_group(group)
        existing = state.get(group.group_id)
        if existing and existing["status"] not in (STATUS_PENDING,):
            print(f"  {group.group_id}: already {existing['status']}, skipping analysis")
            continue

        print(f"  Analyzing {group.group_id} ({len(group.photos)} photos)...")
        try:
            data = analyze_group(
                group.photos,
                api_key=cfg.anthropic_api_key,
                model=cfg.claude_model,
                price_floor=cfg.price_floor,
                insights_context=build_insights_context(cfg.insights_path),
            )
            state.set_analyzed(group.group_id, data)
            print(f"    → {data.title} | ${data.price_usd} | confidence={data.confidence:.2f}")
            if data.confidence < 0.5:
                print(f"    ⚠ Low confidence — review manually before posting")
        except Exception as e:
            state.set_failed(group.group_id, str(e))
            print(f"    ✗ Analysis failed: {e}")


def _post_pending(state: StateDB, driver):
    """Search, optimize, then post all analyzed listings."""
    rows = state.get_by_status(STATUS_ANALYZED)
    if not rows:
        print("No listings ready to post.")
        return

    print(f"\n{len(rows)} listing(s) ready to post.")
    for row in rows:
        print(f"\n{'='*55}")
        print(f"  {row['title']} — ${row['price_usd']}")
        print(f"{'='*55}")
        try:
            # ── Search & optimize ────────────────────────────────────
            market = search_similar(
                driver,
                title=row["title"],
                category=row["category"] or "",
                max_results=cfg.search_result_count,
            )
            optimized = optimize_listing(
                group_id=row["group_id"],
                title=row["title"],
                brand=row["brand"],
                category=row["category"] or "",
                description=row["description"] or "",
                price_usd=row["price_usd"],
                condition=row["condition"] or "",
                size=row["size"] or "",
                market=market,
                api_key=cfg.anthropic_api_key,
                model=cfg.claude_model,
                price_floor=cfg.price_floor,
            )
            state.set_optimized(
                row["group_id"],
                title=optimized["title"],
                description=optimized["description"],
                price_usd=optimized["price_usd"],
                hashtags=optimized["hashtags"],
                market_data={"query": market.query, "price_summary": market.price_summary()},
            )

            # ── Build photo list with cover photo first ──────────────
            photos = [str(Path(p).resolve()) for p in json.loads(row["photo_paths"])]
            cover_idx = row["cover_photo_index"] or 0
            if 0 < cover_idx < len(photos):
                photos = [photos[cover_idx]] + [p for i, p in enumerate(photos) if i != cover_idx]

            listing = {
                "group_id": row["group_id"],
                "title": optimized["title"],
                "description": optimized["description"],
                "price_usd": optimized["price_usd"],
                "photos": photos,
                "category": row["category"],
                "condition": row["condition"],
                "color": row["color"] or "",
                "size": row["size"],
                "brand": row["brand"],
            }
            url = post_listing(
                driver,
                listing,
                auto_submit=cfg.auto_submit,
                screenshot_dir=Path("/Users/bridgetdipalermo/depop/depop-autolist/data/screenshots"),
            )
            state.set_posted(row["group_id"], url)
            print(f"  ✓ Posted: {url}")
        except KeyboardInterrupt:
            print("  Skipped.")
            state.set_skipped(row["group_id"])
        except Exception as e:
            state.set_failed(row["group_id"], str(e))
            print(f"  ✗ Failed: {e}")


@click.group()
def main():
    """depop-autolist — AI-powered Depop listing automation."""
    pass


@main.command()
@click.option('--scan/--no-scan', default=False, help='Scan watch folder for new photos first')
@click.option('--skip-auth', is_flag=True, default=False, help='Skip login — use if already logged in')
def run(scan, skip_auth):
    """Post all analyzed listings."""
    state = StateDB(cfg.state_db_path)

    if scan:
        photos = _scan_folder(cfg.watch_dir)
        _process_photos(photos, state)

    driver = make_driver(cfg.chrome_profile_dir)
    try:
        if not skip_auth:
            ensure_logged_in(
                driver,
                cfg.depop_email,
                cfg.gmail_address,
                cfg.gmail_app_password,
                cfg.magic_link_timeout,
            )
        else:
            print("Skipping auth — opening Depop...")
            driver.get("https://www.depop.com/")
            time.sleep(3)
            input("Make sure you're logged in in the browser, then press Enter... ")
        if cfg.peak_posting_enabled and not is_peak_time(cfg.peak_posting_hours, cfg.post_timezone):
            nxt = format_next_window(cfg.peak_posting_hours, cfg.post_timezone)
            print(f"\nPeak posting is enabled — next window: {nxt}")
            print("Set PEAK_POSTING_ENABLED=false to post immediately.")
        else:
            _post_pending(state, driver)
    finally:
        input("\nPress Enter to close browser...")
        driver.quit()

    print_state_report(state.get_all())


@main.command()
def analyze():
    """Dry run: analyze photos with AI but don't post."""
    state = StateDB(cfg.state_db_path)
    photos = _scan_folder(cfg.watch_dir)
    _process_photos(photos, state)
    print_state_report(state.get_all())


@main.command()
def analytics():
    """Scrape shop analytics and print report."""
    driver = make_driver(cfg.chrome_profile_dir)
    try:
        ensure_logged_in(
            driver,
            cfg.depop_email,
            cfg.gmail_address,
            cfg.gmail_app_password,
            cfg.magic_link_timeout,
        )
        state = StateDB(cfg.state_db_path)
        print(f"Scraping @{cfg.depop_username}...")
        snapshot = scrape_shop(driver, cfg.depop_username)
        save_snapshot(cfg.analytics_path, snapshot)
        update_listing_stats(state, snapshot)
        generate_insights(state, cfg.anthropic_api_key, cfg.claude_model, cfg.insights_path)
        print_report(cfg.analytics_path)
    finally:
        driver.quit()


@main.command()
def status():
    """Show state of all tracked listings."""
    state = StateDB(cfg.state_db_path)
    print_state_report(state.get_all())


@main.command()
@click.option('--skip-auth', is_flag=True, default=False, help='Skip login — use if already logged in')
def refresh(skip_auth):
    """Refresh stale listings to bump them in search results."""
    state = StateDB(cfg.state_db_path)
    driver = make_driver(cfg.chrome_profile_dir)
    try:
        if not skip_auth:
            ensure_logged_in(
                driver,
                cfg.depop_email,
                cfg.gmail_address,
                cfg.gmail_app_password,
                cfg.magic_link_timeout,
            )
        refresh_stale_listings(driver, state, cfg.refresh_after_days, cfg.refresh_max_count)
    finally:
        driver.quit()


@main.command()
def daemon():
    """Watch folder continuously and post new items automatically."""
    state = StateDB(cfg.state_db_path)
    q: queue.Queue = queue.Queue()
    watcher = PhotoWatcher(cfg.watch_dir, q)
    watcher.start()

    driver = make_driver(cfg.chrome_profile_dir)
    try:
        ensure_logged_in(
            driver,
            cfg.depop_email,
            cfg.gmail_address,
            cfg.gmail_app_password,
            cfg.magic_link_timeout,
        )
        print("Daemon running. AirDrop photos to your watch folder.")
        print("Press Ctrl+C to stop.\n")

        last_analytics = 0.0
        last_refresh = 0.0

        while True:
            # Collect all photos currently in queue
            new_photos = []
            try:
                while True:
                    new_photos.append(q.get_nowait())
            except queue.Empty:
                pass

            if new_photos:
                _process_photos(new_photos, state)
                if cfg.peak_posting_enabled:
                    if is_peak_time(cfg.peak_posting_hours, cfg.post_timezone):
                        _post_pending(state, driver)
                    else:
                        nxt = format_next_window(cfg.peak_posting_hours, cfg.post_timezone)
                        print(f"  Photos analyzed and queued — will post at next peak window: {nxt}")
                else:
                    _post_pending(state, driver)
            elif cfg.peak_posting_enabled and is_peak_time(cfg.peak_posting_hours, cfg.post_timezone):
                # Peak window just opened — post anything queued from earlier
                _post_pending(state, driver)

            # Periodic refresh of stale listings (once a day)
            if time.time() - last_refresh > 86400:
                try:
                    refresh_stale_listings(driver, state, cfg.refresh_after_days, cfg.refresh_max_count)
                    last_refresh = time.time()
                except Exception as e:
                    print(f"Refresh error: {e}")

            # Periodic analytics + feedback loop
            if time.time() - last_analytics > cfg.analytics_interval_hours * 3600:
                try:
                    snapshot = scrape_shop(driver, cfg.depop_username)
                    save_snapshot(cfg.analytics_path, snapshot)
                    update_listing_stats(state, snapshot)
                    generate_insights(state, cfg.anthropic_api_key, cfg.claude_model, cfg.insights_path)
                    print_report(cfg.analytics_path)
                    last_analytics = time.time()
                except Exception as e:
                    print(f"Analytics error: {e}")

            time.sleep(cfg.daemon_poll_seconds)

    except KeyboardInterrupt:
        print("\nStopping daemon...")
    finally:
        watcher.stop()
        driver.quit()
