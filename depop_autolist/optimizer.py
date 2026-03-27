"""
Listing optimizer — second Claude call that takes initial photo analysis + Depop market data
and returns an optimized listing: better price, keyword-mirrored title, hashtags, enhanced description.
"""

import json
import re

import anthropic

from depop_autolist.browser.searcher import MarketData


OPTIMIZE_PROMPT = """You are optimizing a Depop clothing listing to sell as fast as possible.

ITEM ANALYSIS (from photo):
{listing_json}

MARKET DATA — similar active Depop listings:
{market_json}

Return an optimized listing JSON. Follow these rules exactly:

1. PRICE: Set just below the median similar listing price. Use psychology pricing (e.g. $24 not $25, $18 not $20). Never below {price_floor}. If no market data, keep original price.

2. TITLE: Mirror the most common keywords from similar listing titles. Keep brand + item type + key detail. Max 50 chars.

3. DESCRIPTION: Write 2-3 sentences about the item. Then add:
   - A measurements line if size is available: "Measurements: approx [chest/waist/length based on size label]"
   - "Bundle 2+ items for 10% off! ✨"
   - A blank line
   - Exactly 5 hashtags on one line (format: #tag1 #tag2 #tag3 #tag4 #tag5)

4. HASHTAGS: Choose the 5 most searchable tags. Mix: category keyword + brand (if known) + style/aesthetic + era + occasion. Examples for a floral dress: #floraldress #vintagedress #summerdress #y2kfashion #depopfashion

Return ONLY valid JSON, no markdown, no explanation:
{{
  "title": "...",
  "description": "full description ending with hashtag line",
  "price_usd": integer,
  "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"]
}}"""


def optimize_listing(
    group_id: str,
    title: str,
    brand: str | None,
    category: str,
    description: str,
    price_usd: int,
    condition: str,
    size: str,
    market: MarketData,
    api_key: str,
    model: str,
    price_floor: int = 10,
) -> dict:
    """
    Returns dict with optimized keys: title, description, price_usd, hashtags.
    Falls back to original values if optimization fails — never raises.
    """
    client = anthropic.Anthropic(api_key=api_key)

    listing_json = json.dumps({
        "title": title,
        "brand": brand,
        "category": category,
        "condition": condition,
        "size": size,
        "description": description,
        "price_usd": price_usd,
    }, indent=2)

    market_json = json.dumps({
        "query": market.query,
        "price_summary": market.price_summary(),
        "sample_titles": market.titles[:10],
        "result_count": len(market.results),
    }, indent=2)

    try:
        response = client.messages.create(
            model=model,
            max_tokens=1024,
            messages=[{
                "role": "user",
                "content": OPTIMIZE_PROMPT.format(
                    listing_json=listing_json,
                    market_json=market_json,
                    price_floor=price_floor,
                ),
            }],
        )

        raw = response.content[0].text.strip()
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        if not json_match:
            raise ValueError(f"No JSON in optimizer response: {raw[:200]}")

        data = json.loads(json_match.group())

        optimized_price = max(price_floor, int(data.get("price_usd", price_usd)))
        optimized_title = data.get("title", title)
        optimized_desc = data.get("description", description)
        hashtags = data.get("hashtags", [])[:5]

        print(f"    → optimized: '{optimized_title}' | ${optimized_price} | tags: {' '.join(hashtags)}")

        return {
            "title": optimized_title,
            "description": optimized_desc,
            "price_usd": optimized_price,
            "hashtags": hashtags,
        }

    except Exception as e:
        print(f"    ⚠ Optimizer failed ({e}) — using original analysis")
        return {
            "title": title,
            "description": description,
            "price_usd": price_usd,
            "hashtags": [],
        }
