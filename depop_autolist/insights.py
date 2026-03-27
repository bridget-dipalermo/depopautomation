"""
Analytics feedback loop — analyzes listing performance data and generates
category-level insights to improve future listings.

Insights are stored in data/insights.json and injected into the analyzer
prompt when enough data is available.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import anthropic


INSIGHTS_PROMPT = """You are analyzing Depop listing performance data for a resale seller.

SOLD listings (successfully purchased):
{sold_json}

ACTIVE listings (posted but not yet sold, with like counts):
{active_json}

Based on this data, generate actionable insights to improve future listings. Focus on:
1. Which categories/styles sell fastest
2. Which price points perform best (likes and quick sales)
3. Title keywords that appear in top-performing listings
4. What to emphasize in descriptions for each category

Return a JSON object:
{{
  "top_categories": ["category1", "category2"],
  "pricing_notes": "e.g. dresses under $25 sell 2x faster",
  "title_keywords": ["keyword1", "keyword2", "keyword3"],
  "description_tips": "e.g. mention occasion, add measurements, use trend language",
  "generated_at": "{timestamp}"
}}

Return ONLY valid JSON."""


MIN_DATA_POINTS = 3  # minimum sold listings before generating insights


def generate_insights(
    state,
    api_key: str,
    model: str,
    insights_path: Path,
) -> dict | None:
    """
    Generate category-level insights from listing performance data.
    Returns insights dict if generated, None if not enough data.
    """
    all_rows = state.get_all()

    sold = [
        {
            "title": r["title"],
            "category": r["category"],
            "price_usd": r["price_usd"],
            "days_to_sell": r["days_to_sell"],
            "hashtags": json.loads(r["hashtags"]) if r["hashtags"] else [],
        }
        for r in all_rows
        if r["status"] == "posted" and r["days_to_sell"] is not None
    ]

    if len(sold) < MIN_DATA_POINTS:
        return None  # not enough data yet

    active = [
        {
            "title": r["title"],
            "category": r["category"],
            "price_usd": r["price_usd"],
            "likes": r["likes"] or 0,
            "days_listed": r["days_to_sell"],  # days since posting for active items
        }
        for r in all_rows
        if r["status"] == "posted" and r["likes"] is not None
    ]

    client = anthropic.Anthropic(api_key=api_key)
    timestamp = datetime.now(timezone.utc).isoformat()

    try:
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": INSIGHTS_PROMPT.format(
                    sold_json=json.dumps(sold[:20], indent=2),
                    active_json=json.dumps(active[:20], indent=2),
                    timestamp=timestamp,
                ),
            }],
        )

        raw = response.content[0].text.strip()
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        if not json_match:
            return None

        insights = json.loads(json_match.group())
        _save_insights(insights_path, insights)
        print(f"  Insights updated: {insights.get('pricing_notes', '')}")
        return insights

    except Exception as e:
        print(f"  Insights generation failed: {e}")
        return None


def _save_insights(insights_path: Path, insights: dict):
    insights_path.parent.mkdir(parents=True, exist_ok=True)
    insights_path.write_text(json.dumps(insights, indent=2))


def load_insights(insights_path: Path) -> dict | None:
    """Load the most recent insights, or None if not yet generated."""
    if not insights_path.exists():
        return None
    try:
        return json.loads(insights_path.read_text())
    except Exception:
        return None


def build_insights_context(insights_path: Path) -> str:
    """
    Return a string to inject into the analyzer prompt when insights are available.
    Empty string if no insights yet.
    """
    insights = load_insights(insights_path)
    if not insights:
        return ""

    lines = ["\nSHOP PERFORMANCE INSIGHTS (use to improve this listing):"]
    if insights.get("top_categories"):
        lines.append(f"- Top selling categories: {', '.join(insights['top_categories'])}")
    if insights.get("pricing_notes"):
        lines.append(f"- Pricing: {insights['pricing_notes']}")
    if insights.get("title_keywords"):
        lines.append(f"- High-performing title keywords: {', '.join(insights['title_keywords'])}")
    if insights.get("description_tips"):
        lines.append(f"- Description tips: {insights['description_tips']}")

    return "\n".join(lines)
