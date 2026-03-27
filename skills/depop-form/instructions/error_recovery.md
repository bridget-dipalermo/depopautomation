# Error Recovery

---

## Price field shows 0.00 after fill attempt

**Cause:** Wrong selector, or React didn't register the value change.

**Fix:**
1. Use `input#priceAmount__input` — no other selector is reliable
2. Click the clear button (`button[aria-label='clear the selected value']`) before setting value
3. Call `_react_set_value()` after setting — plain `send_keys` alone is not enough
4. Verify with `el.get_attribute("value")` before proceeding

---

## Submit stays on `/products/create/` (validation error)

**Cause:** A required field was not filled or not registered by React.

**Fix:**
```python
invalid = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
for el in invalid:
    print(el.get_attribute("id"), el.get_attribute("value"))
```
Re-fill any field with `aria-invalid="true"`. Required fields: description, price, package size.

---

## `no such window: target window already closed`

**Cause:** Chrome crashed or was closed between listings.

**Fix:**
```python
try:
    driver.window_handles  # will throw if driver is dead
except Exception:
    driver = make_driver()
    ensure_logged_in(driver)
```
Always guard `driver.window_handles[-1]` with a length check before use.

---

## `list index out of range` on `window_handles[-1]`

**Cause:** Cascade from a prior crash — `window_handles` is an empty list.

**Fix:** Same as above — recreate the driver before the next listing attempt.

---

## Combobox option not found / click does nothing

**Cause:** Option not yet in DOM (search-loaded field), or element not scrolled into view.

**Fix:**
1. Scroll field into view: `driver.execute_script("arguments[0].scrollIntoView(true);", el)`
2. For search-loaded fields (Category, Brand): type more characters to narrow results
3. Use `driver.execute_script("arguments[0].click();", option)` — avoid `.click()` which fails if element is partially off-screen
4. Add `time.sleep(0.3)` after opening dropdown before looking for options

---

## Photo upload fails silently (thumbnails don't appear)

**Cause:** File paths not found, or non-JPEG format.

**Fix:**
1. Confirm all paths exist: `assert all(Path(p).exists() for p in photos)`
2. Confirm format: only `image/jpeg` and `image/png` accepted (not HEIC — must convert first)
3. After `send_keys`, wait for thumbnail: `WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.CSS_SELECTOR, "img[alt='Cover photo']")))`

---

## Description field appears empty after fill

**Cause:** React's `onChange` was not triggered — only DOM value was set.

**Fix:** Always call `_react_set_value(driver, el, text, is_textarea=True)`. Verify with `el.get_attribute("value") != ""`.

---

## Listed as posted but URL is still `/products/create/first/`

**Cause:** Code grabbed `driver.current_url` before navigation completed, or the form rejected submission silently.

**Fix:** Always use `WebDriverWait` to confirm URL change after submit (see `form_flow.md` step 10). Never save a create URL as a listing URL.
