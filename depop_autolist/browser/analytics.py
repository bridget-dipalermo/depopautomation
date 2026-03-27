"""
Scrapes a Depop shop page for analytics: listings, likes, sold count.
Results are appended to analytics.json as timestamped snapshots.
"""

import json
import time
from datetime import datetime, timezone
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def scrape_shop(driver: webdriver.Chrome, username: str) -> dict:
    url = f"https://www.depop.com/{username}/"
    driver.get(url)
    time.sleep(4)

    data = {
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "username": username,
        "url": url,
        "listings": [],
    }

    # Profile stats (sold count etc)
    try:
        stats = driver.find_elements(By.CSS_SELECTOR, "[class*='stat'], [class*='Stats']")
        for s in stats:
            data.setdefault("stats_text", []).append(s.text.strip())
    except Exception:
        pass

    # Listing cards
    try:
        cards = WebDriverWait(driver, 10).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "[class*='ProductCard'], [class*='product-card'], li[class*='styles__Item']")
            )
        )
        for card in cards[:50]:  # cap at 50
            item = {}
            try:
                item["title"] = card.find_element(By.CSS_SELECTOR, "[class*='title'], [class*='Title'], p").text.strip()
            except Exception:
                item["title"] = ""
            try:
                item["price"] = card.find_element(By.CSS_SELECTOR, "[class*='price'], [class*='Price']").text.strip()
            except Exception:
                item["price"] = ""
            try:
                item["url"] = card.find_element(By.TAG_NAME, "a").get_attribute("href")
            except Exception:
                item["url"] = ""
            try:
                # Likes/hearts are shown as a count on listing cards
                likes_el = card.find_element(By.CSS_SELECTOR,
                    "[class*='like'], [class*='Like'], [aria-label*='like'], [aria-label*='Like']")
                likes_text = likes_el.text.strip()
                item["likes"] = int(likes_text) if likes_text.isdigit() else 0
            except Exception:
                item["likes"] = 0
            if item["title"] or item["price"]:
                data["listings"].append(item)
    except Exception:
        pass

    data["listing_count"] = len(data["listings"])
    return data


def update_listing_stats(state, snapshot: dict):
    """
    Cross-reference scraped shop listings with state DB and update likes/stats.
    Matches by URL (most reliable) then falls back to title substring match.
    """
    scraped = snapshot.get("listings", [])
    if not scraped:
        return

    db_rows = state.get_by_status("posted")
    if not db_rows:
        return

    updated = 0
    for row in db_rows:
        db_url = row["depop_url"] or ""
        db_title = (row["title"] or "").lower()

        match = None
        # Try URL match first
        for item in scraped:
            item_url = item.get("url", "")
            if item_url and db_url and (item_url in db_url or db_url in item_url):
                match = item
                break
        # Fallback: title substring match
        if not match and db_title:
            for item in scraped:
                item_title = item.get("title", "").lower()
                if item_title and (db_title[:20] in item_title or item_title[:20] in db_title):
                    match = item
                    break

        if match:
            state.set_listing_stats(
                row["group_id"],
                views=None,  # views not available on public shop page
                likes=match.get("likes"),
            )
            updated += 1

    if updated:
        print(f"  Updated stats for {updated} listing(s)")


def save_snapshot(analytics_path: Path, snapshot: dict):
    analytics_path.parent.mkdir(parents=True, exist_ok=True)
    history = []
    if analytics_path.exists():
        try:
            history = json.loads(analytics_path.read_text())
        except Exception:
            history = []
    history.append(snapshot)
    analytics_path.write_text(json.dumps(history, indent=2))
