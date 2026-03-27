# Combobox Interaction Pattern

All 8 custom dropdown fields on the form use the same React combobox component:
Category, Brand, Condition, Color, Source, Age, Style, Package size.

They all follow the same DOM structure:
```
input#{field}-input        role="combobox"  ← type here
button#{field}-toggle-button               ← click to open without typing
ul#{field}-menu            role="listbox"  ← options appear here
  li#{field}-item-0        role="option"
  li#{field}-item-1
  ...
```

---

## Two interaction modes

### Mode A: Pre-rendered options (Color, Source, Age, Style, Package size)

Options are already in the DOM. Just open and click.

```python
def _select_combobox_by_label(driver, field_id: str, label: str):
    """Click toggle to open, then click the option matching label text."""
    # Open
    toggle = driver.find_element(By.ID, f"{field_id}-toggle-button")
    driver.execute_script("arguments[0].click();", toggle)
    time.sleep(0.3)
    # Click matching option
    option = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
        (By.XPATH, f"//ul[@id='{field_id}-menu']//li[.//p[normalize-space()='{label}']]")
    ))
    driver.execute_script("arguments[0].click();", option)
    time.sleep(0.3)


def _select_combobox_by_id(driver, field_id: str, option_id: str):
    """Click toggle to open, then click option by its element id (most reliable)."""
    toggle = driver.find_element(By.ID, f"{field_id}-toggle-button")
    driver.execute_script("arguments[0].click();", toggle)
    time.sleep(0.3)
    option = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.ID, option_id)))
    driver.execute_script("arguments[0].click();", option)
    time.sleep(0.3)
```

### Mode B: Search-loaded options (Category, Brand, Condition)

Options are not in the DOM until you type. Type to trigger the search, wait for results.

```python
def _select_combobox_search(driver, field_id: str, search_text: str):
    """Type to search, then click the first result."""
    input_el = driver.find_element(By.ID, f"{field_id}-input")
    driver.execute_script("arguments[0].scrollIntoView(true);", input_el)
    input_el.click()
    time.sleep(0.2)
    input_el.send_keys(search_text)
    # Wait for at least one option to appear in the listbox
    option = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
        (By.CSS_SELECTOR, f"#{field_id}-menu li[role='option']")
    ))
    driver.execute_script("arguments[0].click();", option)
    time.sleep(0.3)
```

---

## Field reference

| Field         | field_id         | Mode | Notes |
|---------------|------------------|------|-------|
| Category      | `group`          | B    | Type enough to get unique match, e.g. "Women's wrap" |
| Brand         | `brand`          | B    | Type brand name; leave blank if no match |
| Condition     | `condition`      | B*   | Click toggle — all 5 options appear without typing |
| Color         | `colour`         | A    | British spelling! Up to 2. |
| Source        | `source`         | A    | Optional. Use "Preloved" for used clothing. |
| Age           | `age`            | A    | Optional. Skip unless clearly vintage. |
| Style         | `style`          | A    | Optional. Up to 3. |
| Package size  | `shippingMethods`| A    | Required. Use item id for reliability. |

*Condition behaves like Mode B in the DOM but all options appear immediately on toggle click — no typing needed.

---

## Verifying selection took effect

After selecting any combobox option, verify the input reflects the chosen value:

```python
value = driver.find_element(By.ID, f"{field_id}-input").get_attribute("value")
assert value != "", f"{field_id} selection did not register"
```

---

## If options don't appear

1. Scroll the field into view before interacting
2. Try clicking the input directly instead of the toggle button
3. Add a short `time.sleep(0.5)` after opening before looking for options
4. Check `aria-expanded` on the input — it should be `"true"` when open
