# Skill: depop-form

Fill out and submit the Depop item listing form at `https://www.depop.com/products/create/`.

## When to use this skill

Invoke when you have a `listing` dict (from the state DB or analyzer output) and a live Selenium `driver` pointed at a logged-in Depop session, and you need to post the listing.

## Inputs

```python
listing = {
    "group_id":    str,          # e.g. "IMG_5403"
    "title":       str,          # included in description field
    "description": str,
    "price_usd":   float,
    "category":    str,          # e.g. "dresses" — will be mapped to Depop label
    "brand":       str,
    "condition":   str,          # e.g. "like_new" — will be mapped to Depop label
    "color":       str,          # e.g. "forest green" — will be mapped to Depop label
    "photos":      list[str],    # absolute paths to JPEG files
}
```

See `examples/listing_schema.md` for full field reference and optional fields.

## Output

Returns the URL of the posted listing. If still on `/products/create/` after submit, raises an exception — the form was not accepted (validation error).

## How to complete the form

Follow `instructions/form_flow.md` exactly, in order. Do not skip steps or reorder them.

All custom dropdowns (Category, Brand, Condition, Color, Source, Age, Style, Package size) share the same interaction pattern — read `instructions/combobox_pattern.md` before attempting any dropdown.

If something goes wrong, check `instructions/error_recovery.md` before retrying.

## Reference material

- `assets/reference/selectors.md` — verified CSS/id selectors for every field
- `assets/reference/field_options.md` — all valid dropdown values and category taxonomy
- `assets/reference/failure_modes.md` — known bugs, root causes, and fixes
- `assets/html/form_full.html` — live DOM snapshot of the form
- `assets/screenshots/` — success and failure visual references

## Running evals

```bash
cd skills/depop-form
python eval/run_eval.py
```

See `eval/README.md` for details.
