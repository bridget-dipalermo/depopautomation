"""
Depop authentication via magic link.
1. Navigates to magic link request page and submits email.
2. Reads the magic link from Gmail via IMAP (no clicking required).
3. Navigates to the magic link URL in the browser to log in.
Session is saved in the persistent Chrome profile.
"""

import email
import imaplib
import re
import time

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def is_logged_in(driver: webdriver.Chrome) -> bool:
    driver.get("https://www.depop.com/")
    time.sleep(3)
    try:
        driver.find_element(By.XPATH, "//*[normalize-space()='Log in']")
        return False
    except Exception:
        return True


def _request_magic_link(driver: webdriver.Chrome, email_addr: str):
    driver.get("https://www.depop.com/magic-link/")
    time.sleep(4)

    # Dismiss cookie banner
    try:
        WebDriverWait(driver, 4).until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(text(),'Accept') or contains(text(),'accept')]")
        )).click()
        time.sleep(1)
    except Exception:
        pass

    for by, sel in [
        (By.CSS_SELECTOR, "input[type='email']"),
        (By.ID, "username"),
        (By.NAME, "username"),
        (By.TAG_NAME, "input"),
    ]:
        try:
            f = WebDriverWait(driver, 4).until(EC.presence_of_element_located((by, sel)))
            f.clear()
            f.send_keys(email_addr)
            f.submit()
            return
        except Exception:
            continue

    raise RuntimeError("Could not find email field on Depop magic link page.")


def _fetch_magic_link_from_gmail(
    gmail_address: str,
    app_password: str,
    timeout: int = 120,
) -> str:
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(gmail_address, app_password)
    mail.select("inbox")

    for _ in range(timeout // 5):
        time.sleep(5)
        for search in [
            '(FROM "login@auth.depop.com" UNSEEN)',
            '(FROM "auth.depop.com" UNSEEN)',
            '(FROM "depop.com" UNSEEN)',
        ]:
            _, data = mail.search(None, search)
            ids = data[0].split()
            if not ids:
                continue

            _, msg_data = mail.fetch(ids[-1], "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])

            body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() in ("text/html", "text/plain"):
                        body += part.get_payload(decode=True).decode(errors="ignore")
            else:
                body = msg.get_payload(decode=True).decode(errors="ignore")

            all_urls = re.findall(r'https?://[^\s"<>\']+', body)

            # Only accept the direct magic-link verify URL — never tracking redirects
            verify = [u for u in all_urls if "depop.com/login/magic-link/verify" in u
                      or "depop.com/magic-link/verify" in u]
            if verify:
                url = verify[0].rstrip(".,;)")  # strip trailing punctuation
                mail.store(ids[-1], "+FLAGS", "\\Seen")
                mail.logout()
                print(f"  Magic link: {url[:80]}...")
                return url

            print(f"  Email found but no verify URL yet, retrying...")

    mail.logout()
    raise RuntimeError(
        f"Depop magic link email not received within {timeout}s. "
        "Check your spam folder or try again."
    )


def ensure_logged_in(
    driver: webdriver.Chrome,
    depop_email: str,
    gmail_address: str,
    gmail_app_password: str,
    timeout: int = 120,
):
    """Log in if not already. Uses magic link auto-fetched from Gmail."""
    if is_logged_in(driver):
        print("Already logged in.")
        return

    print(f"Requesting magic link for {depop_email}...")
    _request_magic_link(driver, depop_email)
    print("Fetching magic link from Gmail...")
    magic_url = _fetch_magic_link_from_gmail(gmail_address, gmail_app_password, timeout)
    print("Navigating to magic link...")
    driver.get(magic_url)

    # Wait up to 15s for redirect away from login page
    for _ in range(15):
        time.sleep(1)
        if "login" not in driver.current_url:
            break

    print(f"  Landed on: {driver.current_url[:80]}")

    # Handle CAPTCHA if it appears
    input("\n  If you see a 'Verify you're human' or CAPTCHA, complete it now.\n  Press Enter when you're fully logged in... ")
    time.sleep(2)

    if "login" in driver.current_url and "magic" not in driver.current_url:
        raise RuntimeError(f"Still on login page. URL: {driver.current_url}")
    print("Logged in successfully. Session saved.")
