"""
Gmail OAuth — replaces IMAP + App Password.
Opens a browser once for "Sign in with Google", saves the token,
auto-refreshes forever after.
"""

import base64
import re
import time
from datetime import date
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def authorize(token_path: Path, client_id: str, client_secret: str) -> None:
    """Run the OAuth flow — opens browser for 'Sign in with Google'.
    Saves token to token_path. Only needs to run once."""
    flow = InstalledAppFlow.from_client_config(
        {
            "installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uris": ["http://localhost"],
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        },
        SCOPES,
    )
    creds = flow.run_local_server(port=0, prompt="consent")
    token_path.parent.mkdir(parents=True, exist_ok=True)
    token_path.write_text(creds.to_json())
    print("  Gmail connected.")


def _get_service(token_path: Path, client_id: str, client_secret: str):
    """Return an authenticated Gmail API service, refreshing token if needed."""
    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json())
        else:
            authorize(token_path, client_id, client_secret)
            creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    return build("gmail", "v1", credentials=creds)


def fetch_magic_link(
    token_path: Path,
    client_id: str,
    client_secret: str,
    timeout: int = 300,
) -> str:
    """Poll Gmail for the most recent Depop magic link email and return the URL."""
    service = _get_service(token_path, client_id, client_secret)
    today = date.today().strftime("%Y/%m/%d")

    elapsed = 0
    while elapsed < timeout:
        time.sleep(3)
        elapsed += 3
        print(f"  Checking Gmail... ({elapsed}s)", end="\r", flush=True)

        try:
            results = service.users().messages().list(
                userId="me",
                q=f'subject:"Log in to Depop with your magic link" after:{today}',
                maxResults=5,
            ).execute()

            messages = results.get("messages", [])
            if not messages:
                continue

            print(f"\n  Found {len(messages)} email(s), checking most recent...")

            msg = service.users().messages().get(
                userId="me",
                id=messages[0]["id"],
                format="full",
            ).execute()

            body = _extract_body(msg)
            urls = re.findall(r'https?://[^\s"<>\']+', body)
            verify = [
                u for u in urls
                if "depop.com/login/magic-link/verify" in u
                or "depop.com/magic-link/verify" in u
            ]

            if verify:
                url = verify[0].rstrip(".,;)")
                print(f"  Magic link: {url[:80]}...")
                return url

        except Exception as e:
            print(f"\n  Gmail check error: {e}")
            continue

    raise RuntimeError(
        f"Depop magic link not received within {timeout}s. "
        "Check that the email arrived in your inbox."
    )


def _extract_body(msg: dict) -> str:
    """Recursively extract text/html or text/plain body from a Gmail API message."""
    def _walk(part: dict) -> str:
        mime = part.get("mimeType", "")
        if mime in ("text/html", "text/plain"):
            data = part.get("body", {}).get("data", "")
            if data:
                return base64.urlsafe_b64decode(data).decode(errors="ignore")
        for sub in part.get("parts", []):
            result = _walk(sub)
            if result:
                return result
        return ""

    return _walk(msg.get("payload", {}))


def is_authorized(token_path: Path) -> bool:
    """Return True if a valid (or refreshable) token exists."""
    if not token_path.exists():
        return False
    try:
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        return creds.valid or (creds.expired and bool(creds.refresh_token))
    except Exception:
        return False
