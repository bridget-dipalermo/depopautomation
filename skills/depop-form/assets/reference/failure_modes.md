# Known Failure Modes

---

## 1. Price field not filled (IMG_5399)

**Symptom:** Screenshot shows `US$ 0.00` after the "filled" stage. Listing was marked `posted` but `depop_url` is the create page, not a real listing URL.

**Root cause:** Old code tried selectors `input[name='price']`, `input[name='itemPrice']`, `input[placeholder='0.00']`, `input[aria-label='Price']`. None of these match the actual DOM. The real selector is `input#priceAmount__input` or `input[data-testid="priceAmount__input"]`.

**Fix:** Use `input#priceAmount__input`. After setting value, fire React's onChange via the `_react_set_value()` JS helper.

**Verification:** After filling, read back `driver.find_element(By.ID, "priceAmount__input").get_attribute("value")` and confirm it equals the expected price before proceeding.

---

## 2. Chrome window closed mid-run (IMG_5406)

**Symptom:** `no such window: target window already closed`

**Root cause:** Chrome crashed or was closed between listing posts. Code assumed a persistent window handle at `driver.window_handles[-1]` but the list was empty or stale.

**Fix:**
- Wrap each listing post in a try/except that catches `NoSuchWindowException`
- On exception: re-create the driver, re-authenticate, and retry
- Before accessing `window_handles[-1]`, check `len(driver.window_handles) > 0`

---

## 3. List index out of range (IMG_5409)

**Symptom:** `list index out of range`

**Root cause:** Cascade from the crash in IMG_5406. `driver.window_handles` was an empty list when code tried `driver.window_handles[-1]`.

**Fix:** Same as failure mode 2 — guard the window handles access. When driver is invalid, recreate it before attempting next listing.

---

## 4. Posted listings have create URL, not listing URL

**Symptom:** `depop_url = https://www.depop.com/products/create/first/` — the state DB shows `posted` but the URL is the form page, not a listing.

**Root cause:** After clicking Continue, the code grabbed `driver.current_url` immediately and it was still the create page (validation error prevented navigation, or the page hadn't redirected yet).

**How to detect success:** After clicking Continue, wait up to 10 seconds for the URL to change away from `/products/create/`. If it doesn't change, there's a validation error — take a screenshot and check which field is marked `aria-invalid="true"`.

```python
# Wait for URL change after Continue
try:
    WebDriverWait(driver, 10).until(lambda d: "/products/create" not in d.current_url)
    listing_url = driver.current_url  # real listing URL
except TimeoutException:
    # still on create page — validation error
    take_screenshot("validation_error")
    raise Exception("Form submission failed — URL did not change after Continue")
```

---

## 5. Description not being typed (intermittent)

**Symptom:** Description field appears empty in screenshots despite code running `_fill_description`.

**Root cause:** React-controlled textarea. `send_keys` alone doesn't reliably trigger React's `onChange`. The `_react_set_value()` JS approach must be used.

**Fix:** Always call `_react_set_value(driver, el, text, is_textarea=True)` after `send_keys`. Verify by reading back `el.get_attribute("value")`.

---

## 6. Package size dropdown not selected

**Symptom:** Dropdown shows open state in screenshot but no option is visually selected; form rejects submission.

**Root cause:** Old code used XPath text matching against "Small" but the option is inside a nested `<p>` tag — direct `li` text match fails. The `li` itself doesn't contain "Small" as direct text content.

**Fix:** Use `li#shippingMethods-item-2` for Small, or match via `//li[@id='shippingMethods-item-2']`. See `selectors.md` for the full id-to-label mapping.
