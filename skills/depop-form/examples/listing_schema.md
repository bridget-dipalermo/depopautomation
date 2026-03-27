# Listing Dict Schema

The `listing` dict passed to `post_listing()` — keys, types, and how they map to form fields.

## Required fields

| Key           | Type        | Form field         | Notes |
|---------------|-------------|-------------------|-------|
| `group_id`    | `str`       | (internal only)   | Used for screenshot naming and state DB |
| `title`       | `str`       | Description       | Prepended to description with two newlines |
| `description` | `str`       | Description       | Combined with title into one textarea |
| `price_usd`   | `float`     | Item price        | Injected into `#priceAmount__input` |
| `photos`      | `list[str]` | Photos            | Absolute paths to JPEG files, max 8 |

## Required for good listings (not form-required but strongly recommended)

| Key           | Type  | Form field  | Valid values | Notes |
|---------------|-------|-------------|-------------|-------|
| `category`    | `str` | Category    | Claude output e.g. `"dresses"` | Must be mapped to Depop label via `field_options.md` |
| `condition`   | `str` | Condition   | `new`, `like_new`, `excellent`, `good`, `fair` | Must be mapped to Depop display label |
| `brand`       | `str` | Brand       | Any brand name | Leave blank if not recognized by Depop search |
| `color`       | `str` | Color       | Claude description e.g. `"forest green"` | Must be mapped to one of Depop's 19 color labels |

## Optional fields

| Key           | Type  | Form field  | Notes |
|---------------|-------|-------------|-------|
| `package_size`| `str` | Package size | Default: `"Small"`. Options: `"Extra extra small"`, `"Extra small"`, `"Small"`, `"Medium"`, `"Large"`, `"Extra large"` |
| `source`      | `str` | Source      | Default: `"Preloved"` for used items. See `field_options.md`. |
| `style`       | `str` | Style       | e.g. `"Boho"`. Up to 3. Skip if unclear. |

## Internal-only fields (from state DB, not used by poster)

| Key           | Type    | Notes |
|---------------|---------|-------|
| `confidence`  | `float` | Claude's confidence score 0.0–1.0 |
| `listing_data`| `str`   | Raw JSON from Claude |
