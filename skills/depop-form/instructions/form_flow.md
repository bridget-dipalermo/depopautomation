# Form Flow — Step-by-Step

Complete these steps in order. The form is a single scrollable page — do not click Continue until all fields are filled.

---

## 0. Navigate and wait

```python
driver.get("https://www.depop.com/products/create/")
WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.ID, "upload-input__input"))
)
```

---

## 1. Upload photos

```python
input_el = driver.find_element(By.ID, "upload-input__input")
input_el.send_keys("\n".join(str(p) for p in listing["photos"]))
# Wait for thumbnails to render
WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.CSS_SELECTOR, "img[alt='Cover photo']"))
)
```

- Do NOT use JS to unhide the input — it is already in the DOM and accepts `send_keys` directly.
- Max 8 photos. Send all paths in one `send_keys` call, newline-separated.
- Wait for thumbnails before proceeding — photo upload is async.

---

## 2. Fill description

```python
el = driver.find_element(By.ID, "description")
driver.execute_script("arguments[0].scrollIntoView(true);", el)
el.click()
_react_set_value(driver, el, combined_text, is_textarea=True)
```

- Combine title + "\n\n" + description into one string.
- Must use `_react_set_value()` — React won't register plain `send_keys` reliably.
- Max 1000 characters including hashtags.

---

## 3. Select Category

```python
_select_combobox(driver, "group", listing["category_label"])
# e.g. category_label = "Women's dresses"
```

- Map Claude's `category` value → Depop display label using the table in `assets/reference/field_options.md`.
- Type enough of the label to get a unique match, then click `li#group-item-0`.
- See `instructions/combobox_pattern.md` for full interaction.

---

## 4. Select Brand

```python
_select_combobox(driver, "brand", listing["brand"])
```

- Type the brand name. Wait up to 5s for a match to appear.
- If no match appears, clear the field and leave blank — brand is not required.

---

## 5. Select Condition

```python
_select_combobox(driver, "condition", listing["condition_label"])
# e.g. condition_label = "Like new"
```

- Map Claude's `condition` value → Depop display label using the table in `assets/reference/field_options.md`.
- Click toggle button first (`button#condition-toggle-button`) — all options appear without typing.

---

## 6. Select Color

```python
_select_combobox(driver, "colour", listing["color_label"])
# e.g. color_label = "Green"
```

- Note British spelling: field id is `colour-input`, menu is `colour-menu`.
- Map Claude's color description → closest Depop color label (see `field_options.md`).
- Options are pre-rendered — click immediately after opening, no typing needed.
- Up to 2 colors allowed. For "Multi" items (floral, patterned), select "Multi".

---

## 7. Fill price

```python
el = driver.find_element(By.ID, "priceAmount__input")
driver.execute_script("arguments[0].scrollIntoView(true);", el)
el.click()
# Clear existing value first
driver.find_element(By.CSS_SELECTOR, "button[aria-label='clear the selected value']").click()
_react_set_value(driver, el, str(listing["price_usd"]))
```

- Selector: `input#priceAmount__input` or `input[data-testid="priceAmount__input"]`
- Type: `number`. Must use `_react_set_value()` after setting value.
- Click the clear button (×) first to remove the default `0.00` before setting new value.
- **Verify:** read back `el.get_attribute("value")` and confirm it matches before continuing.

---

## 8. Select Package size

```python
_select_combobox_by_id(driver, "shippingMethods", "shippingMethods-item-2")
# item-2 = "Small" (under 12oz) — default for most clothing
```

- Use item id directly for reliability — see size table in `field_options.md`.
- Default: `shippingMethods-item-2` (Small, under 12oz) for standard clothing.
- Heavier items (coats, boots): use `shippingMethods-item-3` (Medium) or `shippingMethods-item-4` (Large).

---

## 9. Verify all required fields before submitting

Before clicking Continue, verify:

```python
assert driver.find_element(By.ID, "description").get_attribute("value") != ""
assert driver.find_element(By.ID, "priceAmount__input").get_attribute("value") not in ("", "0", "0.00")
# Check no aria-invalid="true" on required fields
invalid = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
assert len(invalid) == 0, f"Validation errors on: {[el.get_attribute('id') for el in invalid]}"
```

---

## 10. Submit

```python
btn = driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
driver.execute_script("arguments[0].scrollIntoView(true);", btn)
driver.execute_script("arguments[0].click();", btn)

# Wait for navigation away from the create page
try:
    WebDriverWait(driver, 10).until(
        lambda d: "/products/create" not in d.current_url
    )
    listing_url = driver.current_url
except TimeoutException:
    # Still on create page = validation error
    invalid = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
    raise Exception(
        f"Submit failed — still on create page. Invalid fields: "
        f"{[el.get_attribute('id') for el in invalid]}"
    )
```

- Success: URL changes away from `/products/create/`.
- The new URL is the actual listing URL — save this to the state DB.
