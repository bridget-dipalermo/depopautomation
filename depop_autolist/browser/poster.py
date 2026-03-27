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


def _select_combobox_by_label(driver, field_id: str, label: str):
    """Open a pre-rendered combobox (toggle button) and click the option matching label text."""
    toggle = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, f"{field_id}-toggle-button"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
    time.sleep(0.3)
    driver.execute_script("arguments[0].click();", toggle)
    time.sleep(0.4)
    # Try p-tag selector first (some comboboxes wrap text in <p>), then plain text match
    try:
        option = WebDriverWait(driver, 4).until(EC.element_to_be_clickable(
            (By.XPATH, f"//ul[@id='{field_id}-menu']//li[.//p[normalize-space()='{label}']]")
        ))
    except TimeoutException:
        option = WebDriverWait(driver, 4).until(EC.element_to_be_clickable(
            (By.XPATH, f"//ul[@id='{field_id}-menu']//li[.//*[normalize-space(text())='{label}'] or normalize-space(text())='{label}']")
        ))
    driver.execute_script("arguments[0].click();", option)
    time.sleep(0.3)


def _select_combobox_by_item_id(driver, item_id: str, field_id: str):
    """Open a combobox and click an option by its element id."""
    toggle = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, f"{field_id}-toggle-button"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", toggle)
    time.sleep(0.3)
    driver.execute_script("arguments[0].click();", toggle)
    time.sleep(0.4)
    option = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.ID, item_id)))
    driver.execute_script("arguments[0].click();", option)
    time.sleep(0.3)


def _select_combobox_search(driver, field_id: str, search_text: str) -> bool:
    """Type to search a dynamic combobox, click first result. Returns False if no match."""
    input_el = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, f"{field_id}-input"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
    time.sleep(0.3)
    # Chain click + pause + send_keys in one ActionChains call to preserve focus and avoid key drops
    ActionChains(driver).click(input_el).pause(0.4).send_keys(search_text).perform()
    time.sleep(0.5)  # Give React time to render search results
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
    """Select category using short search term + suggestion chip fallback."""
    search_term = CATEGORY_SEARCH.get(category_key, category_key)
    chip_text = CATEGORY_CHIPS.get(category_key, "")

    input_el = WebDriverWait(driver, 8).until(
        EC.element_to_be_clickable((By.ID, "group-input"))
    )
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
    time.sleep(0.3)
    # Chain click + pause + type in one call so focus is held through React re-render
    ActionChains(driver).click(input_el).pause(0.4).send_keys(search_term).perform()
    time.sleep(1.0)  # Give React virtual list time to filter

    # 1. Try dropdown menu — look for a li that actually contains our search term text
    try:
        # Wait for any li, then verify it's relevant (not a leftover/unfiltered result)
        option = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
            (By.XPATH, f"//ul[@id='group-menu']//li[contains(translate(normalize-space(.), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{search_term.lower()}')]")
        ))
        driver.execute_script("arguments[0].click();", option)
        time.sleep(0.3)
        val = input_el.get_attribute("value")
        print(f"  category: {val or search_term} (menu)")
        return True
    except TimeoutException:
        pass

    # 2. Fall back to suggestion chip
    if chip_text:
        try:
            chip = driver.find_element(
                By.XPATH, f"//*[normalize-space(text())='{chip_text}']"
            )
            driver.execute_script("arguments[0].click();", chip)
            time.sleep(0.3)
            print(f"  category: {chip_text} (chip fallback)")
            return True
        except Exception:
            pass

    input_el.clear()
    print(f"  Category selection failed for '{category_key}' — skipping")
    return False


def _select_size(driver, size: str) -> bool:
    """Select a clothing size via the variants search input + synthetic mouse events on option."""
    try:
        input_el = WebDriverWait(driver, 8).until(
            EC.element_to_be_clickable((By.ID, "variants-input"))
        )
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", input_el)
        time.sleep(0.3)
        # Click input + type size to filter options
        ActionChains(driver).click(input_el).pause(0.4).send_keys(size).perform()
        time.sleep(0.8)

        # Find matching option — exact match preferred to avoid M matching S/M
        try:
            option = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
                (By.XPATH, f"//ul[@id='variants-menu']//li[normalize-space(.)='{size}']")
            ))
        except TimeoutException:
            # Fall back to contains match
            option = WebDriverWait(driver, 3).until(EC.element_to_be_clickable(
                (By.CSS_SELECTOR, "#variants-menu li")
            ))

        # Dispatch full mouse event sequence — React listens to mousedown to select before blur
        driver.execute_script("""
            var el = arguments[0];
            ['mouseenter', 'mouseover', 'mousedown', 'mouseup', 'click'].forEach(function(type) {
                el.dispatchEvent(new MouseEvent(type, {bubbles: true, cancelable: true}));
            });
        """, option)
        time.sleep(0.5)
        return True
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
    # Condition uses toggle-button (all 5 options appear pre-rendered), not search input
    cond_label = listing.get("condition_label") or CONDITION_MAP.get(
        listing.get("condition", "").lower(), ""
    )
    if cond_label:
        try:
            _select_combobox_by_label(driver, "condition", cond_label)
            print(f"  condition: {cond_label}")
        except Exception as e:
            print(f"  Condition selection failed ({cond_label}): {e}")

    # ── 6. Color ─────────────────────────────────────────────────────────────
    color_raw = listing.get("color", "").lower()
    color_label = listing.get("color_label") or COLOR_MAP.get(color_raw, "")
    if color_label:
        try:
            _select_combobox_by_label(driver, "colour", color_label)
        except Exception as e:
            print(f"  Color selection failed ({color_label}): {e}")

    # ── 7. Price ─────────────────────────────────────────────────────────────
    _fill_price(driver, listing.get("price_usd", 0))

    # ── 8. Size / Variants ───────────────────────────────────────────────────
    size = listing.get("size", "")
    if size:
        if _select_size(driver, size):
            print(f"  size: {size}")
        else:
            print(f"  Size not selected — continuing")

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

    # Find the "Post" button by text — avoids accidentally clicking "Save draft"
    try:
        btn = WebDriverWait(driver, 8).until(EC.element_to_be_clickable(
            (By.XPATH, "//button[@type='submit' and (normalize-space(.)='Post' or normalize-space(.)='post')]")
        ))
    except TimeoutException:
        # Fallback: look for any button with "Post" in its text
        btn = WebDriverWait(driver, 5).until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(normalize-space(.), 'Post') and not(contains(normalize-space(.), 'draft'))]")
        ))
    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", btn)
    time.sleep(0.5)
    driver.execute_script("arguments[0].click();", btn)
    print(f"  Clicked Post ({btn.text!r})...")

    # Wait for URL to change away from create page
    try:
        WebDriverWait(driver, 15).until(
            lambda d: "/products/create" not in d.current_url
        )
        listing_url = driver.current_url
        print(f"  Posted: {listing_url}")
        return listing_url
    except TimeoutException:
        invalid = driver.find_elements(By.CSS_SELECTOR, "[aria-invalid='true']")
        invalid_ids = [el.get_attribute("id") for el in invalid]
        if screenshot_dir:
            driver.save_screenshot(str(Path(screenshot_dir) / f"{group_id}_submit_error.png"))
        raise RuntimeError(
            f"Submit failed — still on create page. "
            f"Invalid fields: {invalid_ids}. "
            f"Form errors: {errors}"
        )
