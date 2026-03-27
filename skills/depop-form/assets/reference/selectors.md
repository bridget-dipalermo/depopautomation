# Depop Form — Verified Selectors Reference

Extracted from live DOM at `https://www.depop.com/products/create/`.
These are confirmed stable identifiers — use `id` and `data-testid` selectors as the primary approach.

---

## Photos

```
input#upload-input__input
input[data-testid="upload-input__input"]
```
- Type: `file`, accepts `image/jpeg, image/png`, `multiple` allowed
- Already visible in DOM — do NOT use JS to unhide it. Send file paths directly via `send_keys`.
- Slot labels (cosmetic only, not separate inputs): Cover photo, Front, Back, Side, Label, Detail, Flaw

---

## Description

```
textarea#description
textarea[name="description"]
```
- Placeholder: `eg. small grey Nike t-shirt, only worn a few times`
- React-controlled. Must use `_react_set_value()` after `send_keys` to fire the onChange event.
- Max 1000 characters (includes hashtags). Counter shown in footer.

---

## Info Section

All three fields use the same **custom combobox** pattern (NOT a native `<select>`).

### Category
```
input#group-input          ← type here to search
ul#group-menu              ← options appear here after typing
```
- `aria-controls="group-menu"`, `role="combobox"`
- Options are **dynamically loaded** — "No option" shows until you type. Must type to trigger search, then click a result from the listbox.
- Category hierarchy exists (subcategories appear after selecting a top-level group). See `field_options.md`.

### Brand
```
input#brand-input          ← type to search
ul#brand-menu              ← virtual list, options load as you type
```
- Virtual list — renders lazily. Type the brand name and wait for it to appear, then click.
- If brand not found, leave blank (not required).

### Condition
```
input#condition-input      ← type or click toggle
ul#condition-menu          ← options appear after interaction
```
- Also dynamic — click the toggle button (`button#condition-toggle-button`) to open, then select from listbox.
- See `field_options.md` for valid condition values.

---

## Enhance Your Listing

All fields use the same combobox pattern. **Unlike Category/Brand/Condition, these options are pre-rendered in the DOM** and visible even before interaction.

### Color (note: British spelling in DOM)
```
input#colour-input
ul#colour-menu
li#colour-item-{N}         ← click to select
```
Valid options (exact text, in order):
Black, Grey, White, Brown, Tan, Cream, Yellow, Red, Burgundy, Orange, Pink, Purple, Blue, Navy, Green, Khaki, Multi, Silver, Gold
- Up to 2 colors allowed.

### Source
```
input#source-input
ul#source-menu
li#source-item-{N}
```
Valid options: Vintage, Preloved, Reworked / Upcycled, Custom, Handmade, Deadstock, Designer, Repaired
- Up to 2 allowed.

### Age
```
input#age-input
ul#age-menu
li#age-item-{N}
```
Valid options: Modern, 00s, 90s, 80s, 70s, 60s, 50s, Antique
- Up to 1 allowed.

### Style
```
input#style-input
ul#style-menu
li#style-item-{N}
```
Valid options: Streetwear, Sportswear, Loungewear, Goth, Retro, Boho, Western, Indie, Skater, Rave, Costume, Cosplay, Grunge, Emo, Minimalist, Preppy, Avant Garde, Punk, Glam, Regency, Casual, Utility, Futuristic, Cottage, Fairy, Kidcore, Y2K, Biker, Gorpcore, Twee, Coquette, Whimsygoth
- Up to 3 allowed.

---

## Item Price

```
input#priceAmount__input
input[data-testid="priceAmount__input"]
```
- Type: `number`, `step="any"`, `min="0"`
- React-controlled. Use `_react_set_value()` after setting the value.
- **This was the source of the price-not-filling bug.** Old code tried `input[name='price']`, `input[placeholder='0.00']` — neither exists. Use the id.

---

## Shipping

### Domestic shipping radio (pre-selected, do not touch)
```
input#usps__shipping
input[data-testid="usps__shipping__input"]
```

### Package size
```
input#shippingMethods-input        ← combobox trigger
ul#shippingMethods-menu            ← options
li#shippingMethods-item-{N}        ← click to select
```
Valid options (exact text + weight):
| Option text       | Weight      | Item ID                    |
|-------------------|-------------|----------------------------|
| Extra extra small | Under 4oz   | shippingMethods-item-0     |
| Extra small       | Under 8oz   | shippingMethods-item-1     |
| Small             | Under 12oz  | shippingMethods-item-2     |
| Medium            | Under 1lb   | shippingMethods-item-3     |
| Large             | Under 2lb   | shippingMethods-item-4     |
| Extra large       | Under 10lb  | shippingMethods-item-5     |

Recommended default for clothing: **Small** (under 12oz).

### Worldwide shipping (optional checkbox)
```
input[name="isInternationalShippingEnabled"]
input#checkbox-Offer_worldwide_shipping
```

---

## Submit Button

```
button[type="submit"]
```
Text: "Continue"
- This is the ONLY submit button on the form. No need for text-based fallback selectors.
- After clicking, the page navigates to a confirmation/listing page if successful.
- Success: URL changes away from `/products/create/`
- Still on create page after clicking = validation error (missing required field)

---

## Combobox Interaction Pattern

All custom dropdowns (Category, Brand, Condition, Color, Source, Age, Style, Package size) follow this pattern:

```python
# 1. Click the input to focus/open
input_el = driver.find_element(By.ID, "{field}-input")
input_el.click()

# 2a. For pre-rendered options (Color, Source, Age, Style, Package size):
#     The ul is in the DOM but hidden via CSS (--display: none).
#     Clicking the input or toggle button makes it visible.
#     Then click the matching li by id or text.
option = driver.find_element(By.ID, "{field}-item-{N}")
driver.execute_script("arguments[0].click();", option)

# 2b. For search-loaded options (Category, Brand, Condition):
#     Type the value to trigger the search, wait for options to appear in ul,
#     then click the matching li.
input_el.send_keys("Dresses")
option = WebDriverWait(driver, 5).until(
    EC.element_to_be_clickable((By.XPATH, f"//ul[@id='{field}-menu']//li[contains(., 'Dresses')]"))
)
driver.execute_script("arguments[0].click();", option)
```
