"""
Depop listing poster — rewritten with verified selectors from live DOM.

Replaces depop_autolist/browser/poster.py.

Field selectors sourced from: skills/depop-form/assets/html/form_full.html
Field options sourced from:   skills/depop-form/assets/reference/field_options.md
Interaction patterns from:    skills/depop-form/instructions/combobox_pattern.md
"""

import time
from pathlib import Path

from selenium import webdriver
from selenium.common.exceptions import TimeoutException, NoSuchWindowException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

CREATE_URL = "https://www.depop.com/products/create/"

# Maps Claude's condition output → Depop display label
CONDITION_MAP = {
    "new":           "Brand new",
    "new_with_tags": "Brand new",
    "like_new":      "Like new",
    "excellent":     "Used - Excellent",
    "good":          "Used - Good",
    "fair":          "Used - Fair",
}

# Maps Claude's color description → closest Depop color label
COLOR_MAP = {
    "black": "Black", "grey": "Grey", "gray": "Grey", "white": "White",
    "brown": "Brown", "tan": "Tan", "beige": "Tan", "cream": "Cream",
    "ivory": "Cream", "off-white": "Cream", "yellow": "Yellow",
    "red": "Red", "burgundy": "Burgundy", "wine": "Burgundy",
    "maroon": "Burgundy", "orange": "Orange", "pink": "Pink",
    "rose": "Pink", "blush": "Pink", "hot pink": "Pink",
    "purple": "Purple", "lavender": "Purple", "violet": "Purple",
    "blue": "Blue", "light blue": "Blue", "denim": "Blue",
    "navy": "Navy", "navy blue": "Navy", "dark blue": "Navy",
    "green": "Green", "forest green": "Green", "olive": "Green",
    "sage": "Green", "emerald": "Green", "khaki": "Khaki",
    "silver": "Silver", "gold": "Gold", "metallic": "Gold",
    "multi": "Multi", "floral": "Multi", "multicolor": "Multi",
    "print": "Multi", "patterned": "Multi",
}

# Short search terms for category (no apostrophes — they garble send_keys)
CATEGORY_SEARCH = {
    "dresses":     "dress",
    "tops":        "top",
    "bottoms":     "bottom",
    "jeans":       "jeans",
    "pants":       "pants",
    "shorts":      "shorts",
    "skirts":      "skirt",
    "leggings":    "leggings",
    "outerwear":   "jacket",
    "coats":       "coat",
    "jackets":     "jacket",
    "sweaters":    "sweater",
    "hoodies":     "hoodie",
    "shirts":      "shirt",
    "blouses":     "blouse",
    "crop tops":   "crop top",
    "bodysuits":   "bodysuit",
    "jumpsuits":   "jumpsuit",
    "shoes":       "footwear",
    "sneakers":    "sneaker",
    "boots":       "boot",
    "sandals":     "sandal",
    "bags":        "bag",
    "accessories": "accessory",
}

# Suggestion chip text format (visible below the combobox after typing)
CATEGORY_CHIPS = {
    "dresses":     "Women / Dresses",
    "tops":        "Women / Tops",
    "bottoms":     "Women / Bottoms",
    "jeans":       "Women / Bottoms",
    "pants":       "Women / Bottoms",
    "shorts":      "Women / Bottoms",
    "skirts":      "Women / Bottoms",
    "leggings":    "Women / Bottoms",
    "outerwear":   "Women / Coats and Jackets",
    "coats":       "Women / Coats and Jackets",
    "jackets":     "Women / Coats and Jackets",
    "sweaters":    "Women / Tops",
    "hoodies":     "Women / Tops",
    "shirts":      "Women / Tops",
    "blouses":     "Women / Tops",
    "crop tops":   "Women / Tops",
    "bodysuits":   "Women / Tops",
    "jumpsuits":   "Women / Jumpsuits and Rompers",
    "shoes":       "Women / Footwear",
    "sneakers":    "Women / Footwear",
    "boots":       "Women / Footwear",
    "sandals":     "Women / Footwear",
    "bags":        "Women / Accessories",
    "accessories": "Women / Accessories",
}

# Package size item ids — use id for reliability
PACKAGE_SIZE_IDS = {
    "Extra extra small": "shippingMethods-item-0",
    "Extra small":       "shippingMethods-item-1",
    "Small":             "shippingMethods-item-2",
    "Medium":            "shippingMethods-item-3",
    "Large":             "shippingMethods-item-4",
    "Extra large":       "shippingMethods-item-5",
}
DEFAULT_PACKAGE_SIZE = "shippingMethods-item-2"  # Small, under 12oz


def _react_set_value(driver, el, value: str, is_textarea: bool = False):
    """Set a value on a React-controlled input/textarea and fire onChange."""
    proto = "window.HTMLTextAreaElement.prototype" if is_textarea else "window.HTMLInputElement.prototype"
    driver.execute_script(f"""
        var el = arguments[0];
        var val = arguments[1];
        var nativeSetter = Object.getOwnPropertyDescriptor({proto}, 'value').set;
        nativeSetter.call(el, val);
        el.dispatchEvent(new Event('input', {{ bubbles: true }}));
        el.dispatchEvent(new Event('change', {{ bubbles: true }}));
    """, el, str(value))


def _combobox_select_by_keyboard(driver, input_id: str, label: str, max_options: int = 40) -> bool:
    """
    Select a combobox option by navigating with Arrow Down + Enter.
    Works regardless of CSS display tricks — React always handles keyboard events.
    Uses aria-activedescendant to track which item is highlighted.
    Sends keys directly to the input element (not active element) to guarantee delivery.
    """
    input_el = WebDriverWait(driver, 8).until(
        EC.presence_of_element_located((By.ID, input_id))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
    time.sleep(0.3)
    # Focus the input — try native click first, fall back to JS click
    try:
        input_el.click()
    except Exception:
        driver.execute_script("arguments[0].click();", input_el)
    time.sleep(0.5)
    label_lower = label.strip().lower()
    for _ in range(max_options):
        # Send directly to the input element — guarantees delivery regardless of browser focus
        input_el.send_keys(Keys.ARROW_DOWN)
        time.sleep(0.15)
        # aria-activedescendant tells us which menu item is currently highlighted
        active_id = input_el.get_attribute("aria-activedescendant")
        if not active_id:
            continue
        try:
            active_el = driver.find_element(By.ID, active_id)
            text = driver.execute_script("return arguments[0].innerText;", active_el) or ""
            if text.strip().lower() == label_lower:
                input_el.send_keys(Keys.RETURN)
                time.sleep(0.3)
                return True
        except Exception:
            continue
    return False


def _select_combobox_by_label(driver, field_id: str, label: str):
    """Open a pre-rendered combobox and select the option matching label using keyboard nav."""
    toggle = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, f"{field_id}-toggle-button"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
    time.sleep(0.3)
    if not _combobox_select_by_keyboard(driver, f"{field_id}-input", label):
        raise TimeoutException(f"No option matching '{label}' in #{field_id}-menu")


def _select_combobox_by_item_id(driver, item_id: str, field_id: str):
    """Open a combobox and click an option by its element id."""
    toggle = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, f"{field_id}-toggle-button"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
    time.sleep(0.3)
    driver.execute_script("arguments[0].click();", toggle)
    time.sleep(0.5)
    # Use presence_of — EC.element_to_be_clickable fails on CSS-variable-hidden menus
    option = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, item_id)))
    driver.execute_script("arguments[0].click();", option)
    time.sleep(0.3)


def _select_combobox_search(driver, field_id: str, search_text: str) -> bool:
    """Type to search a dynamic combobox, click first result. Returns False if no match."""
    input_el = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, f"{field_id}-input"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
    time.sleep(0.3)
    # Click to focus, then set value via JS (avoids ActionChains key drops on macOS)
    driver.execute_script("arguments[0].click(); arguments[0].focus();", input_el)
    time.sleep(0.3)
    driver.execute_script("""
        var el = arguments[0], val = arguments[1];
        var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, val);
        el.dispatchEvent(new Event('input', {bubbles: true}));
        el.dispatchEvent(new KeyboardEvent('keydown', {bubbles: true}));
        el.dispatchEvent(new KeyboardEvent('keyup', {bubbles: true}));
    """, input_el, search_text)
    time.sleep(0.8)  # Give React time to render search results
    try:
        # Wait for any li to appear in the menu
        option = WebDriverWait(driver, 6).until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, f"#{field_id}-menu li")
        ))
        driver.execute_script("arguments[0].click();", option)
        time.sleep(0.3)
        return True
    except TimeoutException:
        input_el.clear()
        print(f"  No match for '{search_text}' in {field_id} — skipping")
        return False


def _select_category(driver, category_key: str) -> bool:
    """Select category using short search term + prediction chip fallback."""
    search_term = CATEGORY_SEARCH.get(category_key, category_key)
    chip_text = CATEGORY_CHIPS.get(category_key, "")

    input_el = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, "group-input"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
    time.sleep(0.3)
    # Click to focus, then set value via JS (avoids ActionChains key drops on macOS)
    driver.execute_script("arguments[0].click(); arguments[0].focus();", input_el)
    time.sleep(0.3)
    driver.execute_script("""
        var el = arguments[0], val = arguments[1];
        var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, val);
        el.dispatchEvent(new Event('input', {bubbles: true}));
        el.dispatchEvent(new KeyboardEvent('keydown', {bubbles: true}));
        el.dispatchEvent(new KeyboardEvent('keyup', {bubbles: true}));
    """, input_el, search_term)
    time.sleep(1.2)  # Give React virtual list time to filter

    # 1. Try menu — Depop uses CSS vars for display so element_to_be_clickable fails.
    #    Use presence_of_element_located instead, then JS-click the matching item.
    try:
        WebDriverWait(driver, 5).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#group-menu li"))
        )
        items = driver.find_elements(By.CSS_SELECTOR, "#group-menu li")
        search_lower = search_term.lower()
        match = None
        for item in items:
            if search_lower in item.text.lower():
                match = item
                break
        if not match and items:
            match = items[0]  # First result if no text match
        if match:
            driver.execute_script("arguments[0].click();", match)
            time.sleep(0.5)
            val = input_el.get_attribute("value")
            if val:
                print(f"  category: {val} (menu)")
                return True
    except TimeoutException:
        pass

    # 2. Prediction chip — Depop shows its own photo-based chips (class contains predictionPill).
    #    Prefer our expected chip_text; fall back to first available chip.
    try:
        chips = driver.find_elements(By.CSS_SELECTOR, "[class*='predictionPill']")
        if chips:
            # Try to find chip that matches our expected category
            chosen = None
            if chip_text:
                for chip in chips:
                    chip_label = chip.text.replace("Apply category prediction", "").strip()
                    if chip_text.lower() in chip_label.lower() or chip_label.lower() in chip_text.lower():
                        chosen = chip
                        chip_text = chip_label
                        break
            if not chosen:
                chosen = chips[0]
                chip_text = chosen.text.replace("Apply category prediction", "").strip()
            driver.execute_script("arguments[0].click();", chosen)
            time.sleep(0.5)
            print(f"  category: {chip_text} (chip fallback)")
            return True
    except Exception:
        pass

    input_el.clear()
    print(f"  Category selection failed for '{category_key}' — skipping")
    return False


def _select_size(driver, size: str) -> bool:
    """Select a clothing size using keyboard navigation (Arrow Down + Enter)."""
    # Letter → numeric size aliases for dress/numeric-size categories
    SIZE_ALIASES = {
        "XS": ["XS", "00", "0", "2"],
        "S":  ["S",  "4",  "6"],
        "M":  ["M",  "8",  "10"],
        "L":  ["L",  "12", "14"],
        "XL": ["XL", "16", "18"],
        "XXL": ["XXL", "2XL", "20"],
        "ONE SIZE": ["One size"],
        "ONE-SIZE": ["One size"],
        "ONESIZE":  ["One size"],
        "OS":       ["One size"],
    }
    try:
        WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.ID, "variants-input"))
        )
        size_upper = size.strip().upper()
        candidates = [size] + SIZE_ALIASES.get(size_upper, [])

        for candidate in candidates:
            if _combobox_select_by_keyboard(driver, "variants-input", candidate, max_options=30):
                print(f"  size: {candidate}")
                return True

        # Last resort: "One size"
        if _combobox_select_by_keyboard(driver, "variants-input", "One size", max_options=5):
            print(f"  size: One size (fallback — '{size}' not found)")
            return True

        print(f"  Size '{size}' not found in menu")
        return False
    except Exception as e:
        print(f"  Size selection failed ({size}): {e}")
        return False


def _select_first_address(driver) -> bool:
    """Select the first available shipping address. Non-fatal if not found."""
    # Try known and likely field ID patterns
    for field_id in ["returnAddress", "shippingAddress", "address", "senderAddress", "shipFromAddress"]:
        try:
            toggle = driver.find_element(By.ID, f"{field_id}-toggle-button")
            driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
            time.sleep(0.3)
            driver.execute_script("arguments[0].click();", toggle)
            time.sleep(0.4)
            items = driver.find_elements(By.CSS_SELECTOR, f"#{field_id}-menu li[role='option']")
            if items:
                driver.execute_script("arguments[0].click();", items[0])
                time.sleep(0.3)
                print("  address: selected first option")
                return True
        except Exception:
            continue

    # Fallback: find any combobox whose label contains "address"
    try:
        label = driver.find_element(By.XPATH,
            "//*[contains(translate(text(),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'select an address')]"
        )
        parent = label.find_element(By.XPATH, "following-sibling::*//button | ../following-sibling::div//button")
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", parent)
        time.sleep(0.3)
        driver.execute_script("arguments[0].click();", parent)
        time.sleep(0.4)
        items = driver.find_elements(By.CSS_SELECTOR, "li[role='option']")
        if items:
            driver.execute_script("arguments[0].click();", items[0])
            time.sleep(0.3)
            print("  address: selected first option (fallback)")
            return True
    except Exception:
        pass

    print("  No address dropdown found — may already be selected")
    return False


def _upload_photos(driver, photo_paths: list[Path]) -> bool:
    if not photo_paths:
        return True
    try:
        # The file input is hidden by CSS — make it interactable before send_keys.
        driver.execute_script("""
            var el = document.getElementById('upload-input__input');
            if (el) {
                el.style.display = 'block';
                el.style.visibility = 'visible';
                el.style.opacity = '1';
                el.style.width = '1px';
                el.style.height = '1px';
                el.removeAttribute('hidden');
            }
        """)
        time.sleep(0.5)
        input_el = driver.find_element(By.ID, "upload-input__input")
        input_el.send_keys("\n".join(str(p) for p in photo_paths))
        # WebDriverWait crashes ChromeDriver right after a React DOM re-render from upload.
        # Sleep + manual check avoids that. 6s for up to 6 photos.
        time.sleep(6)
        imgs = driver.find_elements(By.CSS_SELECTOR, "ul img, [class*='thumbnail'] img, [class*='photo'] img")
        if not imgs:
            # Broader fallback — any new img on the page (upload adds them)
            imgs = driver.find_elements(By.CSS_SELECTOR, "img[src*='blob'], img[src*='data:']")
        if not imgs:
            raise RuntimeError("Photos sent but no thumbnails detected after 4s")
        print(f"  Uploaded {len(photo_paths)} photos")
        return True
    except Exception as e:
        print(f"  Photo upload failed: {e}")
        return False


def _fill_description(driver, text: str) -> bool:
    try:
        el = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.ID, "description"))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        time.sleep(0.3)
        driver.execute_script("arguments[0].click();", el)
        time.sleep(0.2)
        _react_set_value(driver, el, text, is_textarea=True)
        time.sleep(0.3)
        actual = el.get_attribute("value")
        if not actual:
            print("  Description did not register — retrying")
            el.send_keys(text)
            _react_set_value(driver, el, text, is_textarea=True)
        print(f"  description: {text[:60]}...")
        return True
    except Exception as e:
        print(f"  Description fill failed: {e}")
        return False


def _fill_price(driver, price: float) -> bool:
    try:
        el = WebDriverWait(driver, 8).until(
            EC.presence_of_element_located((By.ID, "priceAmount__input"))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", el)
        # Click clear button to remove default 0.00
        try:
            clear_btn = driver.find_element(
                By.CSS_SELECTOR, "button[aria-label='clear the selected value']"
            )
            driver.execute_script("arguments[0].click();", clear_btn)
            time.sleep(0.2)
        except Exception:
            pass
        el.click()
        time.sleep(0.2)
        _react_set_value(driver, el, str(price))
        time.sleep(0.3)
        # Verify
        actual = el.get_attribute("value")
        if actual in ("", "0", "0.00"):
            print(f"  Price did not register (got '{actual}') — retrying")
            el.click()
            _react_set_value(driver, el, str(price))
            time.sleep(0.3)
        print(f"  price: {price} (actual: {el.get_attribute('value')})")
        return True
    except Exception as e:
        print(f"  Price fill failed: {e}")
        return False


def _verify_form(driver) -> list[str]:
    """Return list of field ids that are invalid or empty before submit."""
    errors = []
    # Check aria-invalid fields
    for el in driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']"):
        errors.append(f"aria-invalid: {el.get_attribute('id')}")
    # Check required fields explicitly
    desc = driver.find_element(By.ID, "description").get_attribute("value")
    if not desc:
        errors.append("description: empty")
    price = driver.find_element(By.ID, "priceAmount__input").get_attribute("value")
    if price in ("", "0", "0.00"):
        errors.append(f"price: '{price}'")
    return errors


def post_listing(
    driver: webdriver.Chrome,
    listing: dict,
    auto_submit: bool = True,
    screenshot_dir: Path | None = None,
) -> str:
    """
    Post one listing to Depop. Returns the listing URL on success.

    listing keys: group_id, title, description, price_usd, photos (list[str]),
                  category, brand, condition, color,
                  category_label (optional — derived from category if absent),
                  condition_label (optional — derived from condition if absent),
                  color_label (optional — derived from color if absent),
                  package_size_item_id (optional — default: shippingMethods-item-2)
    """
    # Guard against dead driver
    try:
        _ = driver.window_handles
    except NoSuchWindowException:
        raise RuntimeError("Driver window is closed — recreate driver before calling post_listing()")

    driver.switch_to.window(driver.window_handles[-1])
    driver.get(CREATE_URL)
    WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.ID, "upload-input__input"))
    )

    group_id = listing.get("group_id", "unknown")

    if screenshot_dir:
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(Path(screenshot_dir) / f"{group_id}_before.png"))

    # ── 1. Photos ────────────────────────────────────────────────────────────
    photos = [Path(p) for p in listing.get("photos", [])]
    if photos and not _upload_photos(driver, photos):
        print("  Photo upload failed — add photos manually")
        input("  Press Enter once photos are added... ")

    driver.execute_script("window.scrollTo(0, 0);")
    time.sleep(0.5)

    # ── 2. Description ───────────────────────────────────────────────────────
    title = listing.get("title", "")
    desc = listing.get("description", "")
    combined = f"{title}\n\n{desc}" if desc and desc != title else title
    _fill_description(driver, combined)

    # ── 3. Category ──────────────────────────────────────────────────────────
    cat_key = listing.get("category", "").lower()
    if cat_key:
        _select_category(driver, cat_key)

    # ── 4. Brand ─────────────────────────────────────────────────────────────
    brand = listing.get("brand", "")
    if brand:
        _select_combobox_search(driver, "brand", brand)

    # ── 5. Condition ─────────────────────────────────────────────────────────
    cond_label = listing.get("condition_label") or CONDITION_MAP.get(
        listing.get("condition", "").lower(), ""
    )
    if cond_label:
        try:
            _select_combobox_by_label(driver, "condition", cond_label)
            print(f"  condition: {cond_label}")
        except Exception as e:
            print(f"  Condition selection failed ({cond_label}): {e}")

    # ── 6. Size / Variants (appears right after condition in the form) ────────
    size = listing.get("size", "")
    if size:
        if _select_size(driver, size):
            print(f"  size: {size}")
        else:
            print(f"  Size not selected — continuing")

    # ── 7. Color ─────────────────────────────────────────────────────────────
    color_raw = listing.get("color", "").lower()
    color_label = listing.get("color_label") or COLOR_MAP.get(color_raw, "")
    if color_label:
        try:
            _select_combobox_by_label(driver, "colour", color_label)
        except Exception as e:
            print(f"  Color selection failed ({color_label}): {e}")

    # ── 8. Price ─────────────────────────────────────────────────────────────
    _fill_price(driver, listing.get("price_usd", 0))

    # ── 9. Shipping address ──────────────────────────────────────────────────
    _select_first_address(driver)

    # ── 9. Package size ──────────────────────────────────────────────────────
    size_item_id = listing.get("package_size_item_id") or PACKAGE_SIZE_IDS.get(
        listing.get("package_size", "Small"), DEFAULT_PACKAGE_SIZE
    )
    try:
        _select_combobox_by_item_id(driver, size_item_id, "shippingMethods")
        print(f"  package size: item {size_item_id}")
    except Exception as e:
        print(f"  Package size selection failed: {e}")

    if screenshot_dir:
        driver.save_screenshot(str(Path(screenshot_dir) / f"{group_id}_filled.png"))

    # ── 10. Verify ───────────────────────────────────────────────────────────
    errors = _verify_form(driver)
    if errors:
        print(f"  Form validation issues before submit: {errors}")

    # ── 11. Post ─────────────────────────────────────────────────────────────
    if not auto_submit:
        print(f"\n  Review '{title}' in the browser.")
        input("  Press Enter to submit (Ctrl+C to skip)... ")

    def _click_post_btn():
        try:
            btn = WebDriverWait(driver, 8).until(EC.element_to_be_clickable(
                (By.XPATH, "//button[@type='submit' and (normalize-space(.)='Post' or normalize-space(.)='post')]")
            ))
        except TimeoutException:
            btn = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
                (By.XPATH, "//button[contains(normalize-space(.), 'Post') and not(contains(normalize-space(.), 'draft'))]")
            ))
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", btn)
        print(f"  Clicked Post ({btn.text!r})...")

    _click_post_btn()

    # After clicking Post, wait for navigation away from create page
    # First try: wait up to 30s
    for retry in range(2):
        try:
            WebDriverWait(driver, 30).until(
                lambda d: "/products/create" not in d.current_url
            )
            listing_url = driver.current_url
            print(f"  Posted: {listing_url}")
            return listing_url
        except TimeoutException:
            invalid = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
            invalid_ids = [el.get_attribute("id") for el in invalid]

            # No invalid fields = form was accepted, Depop is just slow to redirect
            if not invalid_ids:
                if retry == 1:
                    break
                print("  Form accepted, waiting for redirect...")
                time.sleep(3)
                continue

            if retry == 1:
                break

            print(f"  Still on create page. Invalid fields: {invalid_ids} — attempting fix...")

            if "variants-input" in invalid_ids:
                print("  Retrying size selection...")
                size = listing.get("size", "")
                if size and _select_size(driver, size):
                    print(f"  size (retry): {size}")
                elif _select_size(driver, "One size"):
                    print("  size (retry): One size fallback")

            if "condition-input" in invalid_ids:
                print("  Retrying condition selection...")
                cond_label = listing.get("condition_label") or CONDITION_MAP.get(
                    listing.get("condition", "").lower(), "Used - Good"
                )
                try:
                    _select_combobox_by_label(driver, "condition", cond_label)
                    print(f"  condition (retry): {cond_label}")
                except Exception as e:
                    print(f"  Condition retry failed: {e}")

            time.sleep(0.5)
            _click_post_btn()

    invalid = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
    invalid_ids = [el.get_attribute("id") for el in invalid]
    if screenshot_dir:
        driver.save_screenshot(str(Path(screenshot_dir) / f"{group_id}_submit_error.png"))
    raise RuntimeError(
        f"Submit failed — still on create page. "
        f"Invalid fields: {invalid_ids}. "
        f"Form errors: {errors}"
    )
