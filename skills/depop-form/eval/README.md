# Eval — Depop Form Filler

Tests that `scripts/poster.py` correctly fills and submits the Depop listing form.

## What it tests

For each case in `eval/cases/`:
1. Navigates to `depop.com/products/create/`
2. Runs `post_listing()` with the case data
3. Takes a screenshot after filling (before submit)
4. Verifies each required field is non-empty and `aria-invalid="false"`
5. If `AUTO_SUBMIT=true`, verifies the URL changed after submit

## Running

```bash
cd /Users/bridgetdipalermo/depop/depop-autolist
python skills/depop-form/eval/run_eval.py
```

Requires:
- `.env` configured with valid credentials
- Active Depop session (run `depop-autolist run --skip-auth` first to establish session, or set `AUTO_SUBMIT=false` to avoid actual posting)

## Pass / fail criteria

| Check | Pass | Fail |
|-------|------|------|
| Description | `value != ""` | empty |
| Price | `value not in ("", "0", "0.00")` | zero or empty |
| Package size | combobox input `value != ""` | empty |
| No validation errors | no `[aria-invalid="true"]` elements | any invalid field |
| URL after submit | URL changed from `/products/create/` | still on create page |

## Adding test cases

Add a JSON file to `eval/cases/` following the schema in `examples/listing_schema.md`. Set `"auto_submit": false` to test field-filling without actually posting.

## Results

Screenshots are saved to `eval/results/{case_name}_{timestamp}_filled.png` after each run.
