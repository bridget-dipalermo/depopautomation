"""
Depop listing refresher — bumps stale listings back to the top of search results.

Depop's "Refresh listing" button re-queues a listing as if it were newly posted.
This module navigates to each stale listing's edit page and clicks that button.

Selectors may need updating after Depop frontend deployments.
"""

import time

from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

# The refresh/bump button on the listing edit page
REFRESH_BUTTON_SELECTORS = [
    "button[data-testid='refresh-listing']",
    "button[aria-label*='Refresh']",
    "button[aria-label*='refresh']",
    "button[class*='refresh']",
]

# Confirmation dialog "Yes" button (Depop may show a confirmation)
CONFIRM_SELECTORS = [
    "button[data-testid='confirm-refresh']",
    "button[aria-label='Confirm']",
    "dialog button:last-child",
]


def _find_refresh_button(driver):
    for sel in REFRESH_BUTTON_SELECTORS:
        els = driver.find_elements(By.CSS_SELECTOR, sel)
        if els:
            return els[0]
    return None


def refresh_listing(driver, depop_url: str) -> bool:
    """
    Navigate to a listing's edit page and click the refresh button.
    Returns True if refresh succeeded, False otherwise.
    """
    # Depop listing URLs look like depop.com/products/username-item-slug-123/
    # The edit page is the same URL with /edit appended, or accessible via the listing page
    edit_url = depop_url.rstrip("/") + "/edit/"

    try:
        driver.get(edit_url)
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "main, [role='main']"))
        )
        time.sleep(1.5)
    except Exception:
        print(f"    Could not load listing edit page: {edit_url}")
        return False

    btn = _find_refresh_button(driver)
    if not btn:
        # Try the listing page itself instead of /edit/
        try:
            driver.get(depop_url)
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "main, [role='main']"))
            )
            time.sleep(1.0)
            btn = _find_refresh_button(driver)
        except Exception:
            pass

    if not btn:
        print(f"    Refresh button not found — selector may need updating (see skills/depop-search/)")
        return False

    try:
        driver.execute_script("arguments[0].scrollIntoView(true);", btn)
        time.sleep(0.3)
        driver.execute_script("arguments[0].click();", btn)
        time.sleep(0.8)

        # Handle confirmation dialog if it appears
        for sel in CONFIRM_SELECTORS:
            els = driver.find_elements(By.CSS_SELECTOR, sel)
            if els:
                driver.execute_script("arguments[0].click();", els[0])
                time.sleep(0.5)
                break

        return True
    except Exception as e:
        print(f"    Refresh click failed: {e}")
        return False


def refresh_stale_listings(driver, state, refresh_after_days: int, max_refreshes: int):
    """
    Find all posted listings older than refresh_after_days and refresh them,
    up to max_refreshes times per listing.
    """
    rows = state.get_stale_posted(refresh_after_days, max_refreshes)
    if not rows:
        return

    print(f"\n  {len(rows)} stale listing(s) to refresh.")
    for row in rows:
        url = row["depop_url"]
        if not url:
            continue
        count = row["refresh_count"] or 0
        print(f"  Refreshing '{row['title']}' (refresh #{count + 1})...")
        if refresh_listing(driver, url):
            state.set_refreshed(row["group_id"])
            print(f"    ✓ Refreshed")
        else:
            print(f"    ✗ Failed to refresh")
