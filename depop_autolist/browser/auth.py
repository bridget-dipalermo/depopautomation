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
from datetime import date, datetime, timezone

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
    requested_at: datetime | None = None,
) -> str:
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(gmail_address, app_password)
    mail.select("inbox")

    today = date.today().strftime("%d-%b-%Y")  # e.g. 28-Mar-2026
    for _ in range(timeout // 5):
        time.sleep(5)
        for search in [
            f'(FROM "login@auth.depop.com" SINCE {today})',
            f'(FROM "auth.depop.com" SINCE {today})',
            f'(FROM "depop.com" SINCE {today})',
        ]:
            _, data = mail.search(None, search)
            ids = data[0].split()
            if not ids:
                continue

            # Find the most recent email that arrived after we requested the link
            target_id = None
            for msg_id in reversed(ids):
                _, hdr_data = mail.fetch(msg_id, "(RFC822.HEADER)")
                hdr = email.message_from_bytes(hdr_data[0][1])
                date_str = hdr.get("Date", "")
                try:
                    from email.utils import parsedate_to_datetime
                    msg_dt = parsedate_to_datetime(date_str)
                    if requested_at and msg_dt.timestamp() < requested_at.timestamp():
                        continue  # skip emails from before we requested the link
                except Exception:
                    pass
                target_id = msg_id
                break

            if not target_id:
                continue

            _, msg_data = mail.fetch(target_id, "(RFC822)")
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
    """Log in if not already. Session is persisted in Chrome profile so this
    is usually a no-op. Falls back to magic link (if Gmail creds configured)
    or a manual login prompt (if not)."""
    if is_logged_in(driver):
        print("Already logged in.")
        return

    # If Gmail credentials are available, use magic link flow
    if gmail_address and gmail_app_password:
        print(f"Requesting magic link for {depop_email}...")
        requested_at = datetime.now(timezone.utc)
        _request_magic_link(driver, depop_email)
        print("Fetching magic link from Gmail...")
        magic_url = _fetch_magic_link_from_gmail(gmail_address, gmail_app_password, timeout, requested_at)
        print("Navigating to magic link...")
        driver.get(magic_url)

        for _ in range(15):
            time.sleep(1)
            if "login" not in driver.current_url:
                break

        print(f"  Landed on: {driver.current_url[:80]}")
        input("\n  If you see a CAPTCHA, complete it now. Press Enter when logged in... ")
        time.sleep(2)
    else:
        # No Gmail creds — ask user to log in manually in the browser window
        driver.get("https://www.depop.com/login/")
        print("\n  Session expired. Please log into Depop in the browser window.")
        input("  Press Enter once you're logged in... ")

    if "login" in driver.current_url and "magic" not in driver.current_url:
        raise RuntimeError(f"Still on login page. URL: {driver.current_url}")
    print("Logged in successfully. Session saved.")
