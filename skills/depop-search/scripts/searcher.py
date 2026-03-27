"""
Depop search scraper — finds similar active listings to inform pricing and keyword optimization.

Selectors sourced from live DOM — may need updating if Depop deploys a new frontend.
See skills/depop-search/instructions/search_flow.md for selector update procedure.
"""

import re
import time
import urllib.parse
from dataclasses import dataclass, field

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

SEARCH_URL = "https://www.depop.com/search/?q={query}"

# CSS selectors for search result cards — update here if scraping breaks
CARD_SELECTORS = [
    "[data-testid='product-card']",
    "li[class*='productCard']",
    "li[class*='ProductCard']",
    "article[class*='product']",
    "li[class*='styles_product']",
]

PRICE_SELECTORS = [
    "[data-testid='product-card__price']",
    "[class*='price__Amount']",
    "[class*='Price__amount']",
    "p[class*='price']",
    "span[class*='price']",
]

TITLE_SELECTORS = [
    "[data-testid='product-card__description']",
    "[class*='productCard__description']",
    "p[class*='description']",
    "span[class*='description']",
]


@dataclass
class SearchResult:
    title: str
    price: float


@dataclass
class MarketData:
    query: str
    results: list[SearchResult] = field(default_factory=list)

    @property
    def prices(self) -> list[float]:
        return [r.price for r in self.results if r.price > 0]

    @property
    def titles(self) -> list[str]:
        return [r.title for r in self.results if r.title]

    def price_summary(self) -> dict:
        if not self.prices:
            return {}
        sorted_p = sorted(self.prices)
        n = len(sorted_p)
        return {
            "min": sorted_p[0],
            "median": sorted_p[n // 2],
            "max": sorted_p[-1],
            "count": n,
            "cheapest_3_avg": sum(sorted_p[:3]) / min(3, n),
        }


def _build_query(title: str, category: str) -> str:
    """Use first 4 words of title for a broad but relevant search."""
    words = title.split()[:4]
    return " ".join(words)


def _find_cards(driver) -> list:
    for sel in CARD_SELECTORS:
        cards = driver.find_elements(By.CSS_SELECTOR, sel)
        if cards:
            return cards
    return []


def _extract_price(card) -> float:
    for sel in PRICE_SELECTORS:
        els = card.find_elements(By.CSS_SELECTOR, sel)
        for el in els:
            text = el.text.strip()
            m = re.match(r'^\$?([\d.]+)$', text)
            if m:
                return float(m.group(1))
    # Fallback: scan all text nodes for a price pattern
    for el in card.find_elements(By.CSS_SELECTOR, "p, span"):
        text = el.text.strip()
        m = re.match(r'^\$?([\d.]+)$', text)
        if m:
            val = float(m.group(1))
            if 1 < val < 500:  # sanity check
                return val
    return 0.0


def _extract_title(card) -> str:
    for sel in TITLE_SELECTORS:
        els = card.find_elements(By.CSS_SELECTOR, sel)
        for el in els:
            text = el.text.strip()
            if len(text) > 5 and not re.match(r'^\$', text):
                return text
    return ""


def search_similar(
    driver,
    title: str,
    category: str,
    max_results: int = 15,
) -> MarketData:
    """
    Search Depop for similar active listings.
    Returns MarketData with prices and titles for optimization.
    Falls back to empty MarketData if search fails — never raises.
    """
    query = _build_query(title, category)
    url = SEARCH_URL.format(query=urllib.parse.quote_plus(query))

    print(f"  Searching Depop: '{query}'...")

    try:
        driver.get(url)
        # Wait for any product card to appear
        WebDriverWait(driver, 10).until(
            lambda d: len(_find_cards(d)) > 0
        )
        time.sleep(1.0)  # let lazy-loaded prices settle
    except Exception:
        print("  Search results did not load — skipping market data")
        return MarketData(query=query)

    cards = _find_cards(driver)
    if not cards:
        print("  No product cards found — selector may need updating (see skills/depop-search/)")
        return MarketData(query=query)

    results = []
    for card in cards[:max_results]:
        try:
            price = _extract_price(card)
            title_text = _extract_title(card)
            if price > 0:
                results.append(SearchResult(title=title_text, price=price))
        except Exception:
            continue

    if results:
        prices = [r.price for r in results]
        print(f"  Found {len(results)} listings — price range ${min(prices):.0f}–${max(prices):.0f}")
    else:
        print("  Could not extract prices from search results — skipping market data")

    return MarketData(query=query, results=results)
