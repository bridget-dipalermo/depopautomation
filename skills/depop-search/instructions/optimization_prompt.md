# Optimization Prompt Reference

The full prompt lives in `depop_autolist/optimizer.py`. This document explains the intent behind each instruction so it can be updated correctly.

## What the optimizer does

Takes the initial photo analysis + Depop market data → returns an optimized listing ready to post.

## Input to Claude

```json
{
  "listing": {
    "title": "...",
    "brand": "...",
    "category": "...",
    "condition": "...",
    "size": "...",
    "description": "...",
    "price_usd": 25
  },
  "market": {
    "query": "Zara Floral Mini Dress",
    "price_summary": {
      "min": 12,
      "median": 22,
      "max": 45,
      "count": 14,
      "cheapest_3_avg": 13.5
    },
    "sample_titles": ["Zara floral dress xs", "Mini floral dress summer ..."],
    "result_count": 14
  }
}
```

## Output from Claude

```json
{
  "title": "Zara Floral Wrap Mini Dress XS",
  "description": "Zara floral wrap mini dress in size XS. Lightweight fabric, perfect for summer or going out. Light wear, no damage.\n\nMeasurements: approx bust 32\", waist 26\", length 33\"\nBundle 2+ items for 10% off! ✨\n\n#floraldress #zaradress #minidress #summerdress #depopfashion",
  "price_usd": 21,
  "hashtags": ["#floraldress", "#zaradress", "#minidress", "#summerdress", "#depopfashion"]
}
```

## Pricing rules

- Target: just below the **median** of similar active listings
- Psychology pricing: use $21 not $22, $24 not $25, $18 not $20
- Never below `price_floor` (default: $10)
- If no market data (0 results), keep original price

## Title rules

- Max 50 characters
- Mirror the most common keywords from similar listing titles
- Keep: Brand + Item type + Key detail (color, pattern, style)
- Avoid: filler words, excessive punctuation

## Description structure

```
[2-3 sentences about the item — brand, style, fabric, condition]

Measurements: approx [chest/bust/waist/length based on size label]
Bundle 2+ items for 10% off! ✨

#tag1 #tag2 #tag3 #tag4 #tag5
```

If measurements can't be estimated from the size label, omit the measurements line.

## Hashtag selection strategy

Choose 5 from these categories:
1. Item type keyword (e.g. `#floraldress`, `#minidress`)
2. Brand tag if brand is known (e.g. `#zara`, `#freepeople`)
3. Style/aesthetic (e.g. `#y2kfashion`, `#cottagecoreaesthetic`, `#vintagevibes`)
4. Occasion/use (e.g. `#summerdress`, `#goingout`, `#casualstyle`)
5. Depop community tag (e.g. `#depopfashion`, `#depop`, `#thriftedfinds`)

## Updating the prompt

Edit `OPTIMIZE_PROMPT` in `depop_autolist/optimizer.py`. The prompt uses `.format()` with these variables:
- `{listing_json}` — serialized listing dict
- `{market_json}` — serialized market data dict
- `{price_floor}` — minimum price from config
