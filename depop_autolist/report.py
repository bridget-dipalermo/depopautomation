"""
Formats analytics snapshots into a readable report.
"""

import json
from pathlib import Path


def print_report(analytics_path: Path):
    if not analytics_path.exists():
        print("No analytics data yet. Run: depop-autolist analytics")
        return

    history = json.loads(analytics_path.read_text())
    if not history:
        print("No analytics data yet.")
        return

    latest = history[-1]
    prev = history[-2] if len(history) > 1 else None

    print(f"\n{'='*55}")
    print(f"  depop-autolist analytics — {latest['scraped_at'][:10]}")
    print(f"{'='*55}")
    print(f"  Shop:     @{latest['username']}")
    print(f"  Listings: {latest['listing_count']}", end="")

    if prev:
        diff = latest['listing_count'] - prev.get('listing_count', 0)
        if diff != 0:
            print(f"  ({'+' if diff > 0 else ''}{diff} since last check)", end="")
    print()

    if latest.get("stats_text"):
        print(f"  Stats:    {' | '.join(latest['stats_text'])}")

    if latest.get("listings"):
        print(f"\n  Active listings:")
        for item in latest["listings"][:10]:
            title = item.get("title", "")[:45]
            price = item.get("price", "")
            print(f"    {price:>6}  {title}")

    print(f"{'='*55}\n")


def print_state_report(rows):
    """Print a summary of the state DB."""
    if not rows:
        print("No listings tracked yet.")
        return

    from collections import Counter
    counts = Counter(row["status"] for row in rows)

    print(f"\n{'='*55}")
    print("  depop-autolist status")
    print(f"{'='*55}")
    for status, count in sorted(counts.items()):
        print(f"  {status:12} {count}")
    print(f"{'='*55}")
    print(f"  {'GROUP':15} {'STATUS':10} {'TITLE':30} {'PRICE':6}")
    print(f"  {'-'*60}")
    for row in rows:
        title = (row["title"] or "")[:28]
        price = f"${row['price_usd']}" if row["price_usd"] else ""
        print(f"  {row['group_id']:15} {row['status']:10} {title:30} {price:6}")
    print()
