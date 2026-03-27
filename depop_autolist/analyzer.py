"""
Claude Vision — analyzes a group of clothing photos and returns structured listing data.
All photos for one item are sent in a single API call for best accuracy.
"""

import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path

import anthropic


@dataclass
class ListingData:
    title: str
    brand: str | None
    category: str
    color: str
    size: str
    condition: str
    description: str
    price_usd: int
    confidence: float
    raw_response: str
    cover_photo_index: int = 0
    hashtags: list = None

    def __post_init__(self):
        if self.hashtags is None:
            self.hashtags = []


PROMPT = """You are analyzing clothing photos for a Depop resale listing.
Examine all photos carefully — they show the same item from different angles.
One photo may show a brand/size label — use it for exact brand and size info.

Return ONLY a valid JSON object with exactly these fields:
{{
  "title": "Brand + Item Type + Key Detail (max 50 chars, e.g. 'Wilfred Black Wrap Dress XS')",
  "brand": "exact brand name from label, or null if not visible",
  "category": "one of: tops, dresses, bottoms, outerwear, shoes, accessories",
  "color": "primary color(s), e.g. 'black' or 'pink floral'",
  "size": "size as labeled (XS/S/M/L/XL or numeric), or 'One Size'",
  "condition": "one of: new_with_tags, like_new, good, fair",
  "description": "2-3 sentences. Mention brand, style details, fabric if visible, condition. Be honest.",
  "price_usd": integer between {price_floor} and 200,
  "confidence": float 0.0-1.0 (how confident you are this is one coherent item),
  "cover_photo_index": integer 0-based index of the photo that best shows the full item (front view, good lighting, no clutter — this becomes the cover photo on Depop)
}}

Pricing guidance (US Depop market rates):
- Fast fashion (Zara, H&M, Wild Fable, Shein): ${price_floor}-25
- Mid-range (Wilfred, Madewell, Banana Republic, Free People): $25-55
- Premium (For Love & Lemons, Reformation, designer): $45-120
- Adjust down for wear, up for tags-on or rare pieces

Return ONLY the JSON. No explanation, no markdown, no code blocks.
{insights_context}"""


def _encode_image(path: Path) -> dict:
    with open(path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    return {
        "type": "image",
        "source": {"type": "base64", "media_type": "image/jpeg", "data": data},
    }


def analyze_group(
    photos: list[Path],
    api_key: str,
    model: str = "claude-haiku-4-5-20251001",
    price_floor: int = 10,
    insights_context: str = "",
) -> ListingData:
    """Send all photos for one item to Claude Vision and return structured listing data."""
    client = anthropic.Anthropic(api_key=api_key)

    content = [_encode_image(p) for p in photos]
    content.append({
        "type": "text",
        "text": PROMPT.format(price_floor=price_floor, insights_context=insights_context),
    })

    response = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[{"role": "user", "content": content}],
    )

    raw = response.content[0].text.strip()

    # Extract JSON even if wrapped in markdown
    json_match = re.search(r'\{.*\}', raw, re.DOTALL)
    if json_match:
        data = json.loads(json_match.group())
    else:
        raise ValueError(f"Could not parse JSON from Claude response: {raw[:200]}")

    n_photos = len(photos)
    cover_idx = int(data.get("cover_photo_index", 0))
    if not (0 <= cover_idx < n_photos):
        cover_idx = 0

    return ListingData(
        title=data.get("title", "Clothing Item"),
        brand=data.get("brand"),
        category=data.get("category", "tops"),
        color=data.get("color", ""),
        size=data.get("size", ""),
        condition=data.get("condition", "good"),
        description=data.get("description", ""),
        price_usd=max(price_floor, int(data.get("price_usd", price_floor))),
        confidence=float(data.get("confidence", 0.8)),
        raw_response=raw,
        cover_photo_index=cover_idx,
    )
