"""
Central configuration — loads .env and exposes a typed Config object.
All modules import: from config import cfg
"""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def _require(key: str) -> str:
    val = os.getenv(key)
    if not val:
        raise ValueError(f"Missing required config: {key}. Set it in your .env file.")
    return val


def _get(key: str, default: str) -> str:
    return os.getenv(key, default)


@dataclass
class Config:
    # Paths
    watch_dir: Path
    converted_dir: Path
    chrome_profile_dir: Path
    state_db_path: Path
    analytics_path: Path
    insights_path: Path

    # Anthropic
    anthropic_api_key: str
    claude_model: str

    # Gmail OAuth (preferred)
    gmail_client_id: str
    gmail_client_secret: str
    gmail_token_path: Path

    # Gmail IMAP (legacy fallback)
    gmail_address: str
    gmail_app_password: str

    # Depop
    depop_email: str
    depop_username: str

    # Grouping
    grouping_strategy: str
    grouping_gap_seconds: int
    photos_per_item_min: int
    photos_per_item_max: int

    # Pricing
    price_floor: int

    # Search & optimization
    search_result_count: int

    # Peak time posting (optional)
    peak_posting_enabled: bool
    peak_posting_hours: list
    post_timezone: str

    # Refresh stale listings
    refresh_after_days: int
    refresh_max_count: int

    # Behavior
    auto_submit: bool
    magic_link_timeout: int
    analytics_interval_hours: int
    daemon_poll_seconds: int


def load_config() -> Config:
    return Config(
        watch_dir=Path(_require("WATCH_DIR")),
        converted_dir=Path(_get("CONVERTED_DIR", "./data/converted")),
        chrome_profile_dir=Path(_get("CHROME_PROFILE_DIR", "./data/chrome_profile")),
        state_db_path=Path(_get("STATE_DB_PATH", "./data/state.db")),
        analytics_path=Path(_get("ANALYTICS_PATH", "./data/analytics.json")),
        insights_path=Path(_get("INSIGHTS_PATH", "./data/insights.json")),
        anthropic_api_key=_require("ANTHROPIC_API_KEY"),
        claude_model=_get("CLAUDE_MODEL", "claude-haiku-4-5-20251001"),
        gmail_client_id=_get("GMAIL_CLIENT_ID", ""),
        gmail_client_secret=_get("GMAIL_CLIENT_SECRET", ""),
        gmail_token_path=Path(_get("GMAIL_TOKEN_PATH", "./data/gmail_token.json")),
        gmail_address=_get("GMAIL_ADDRESS", ""),
        gmail_app_password=_get("GMAIL_APP_PASSWORD", ""),
        depop_email=_require("DEPOP_EMAIL"),
        depop_username=_require("DEPOP_USERNAME"),
        grouping_strategy=_get("GROUPING_STRATEGY", "burst"),
        grouping_gap_seconds=int(_get("GROUPING_GAP_SECONDS", "90")),
        photos_per_item_min=int(_get("PHOTOS_PER_ITEM_MIN", "2")),
        photos_per_item_max=int(_get("PHOTOS_PER_ITEM_MAX", "6")),
        price_floor=int(_get("PRICE_FLOOR", "10")),
        search_result_count=int(_get("SEARCH_RESULT_COUNT", "15")),
        peak_posting_enabled=_get("PEAK_POSTING_ENABLED", "false").lower() == "true",
        peak_posting_hours=[int(h) for h in _get("PEAK_POSTING_HOURS", "18,19,20,21,22").split(",")],
        post_timezone=_get("POST_TIMEZONE", "America/New_York"),
        refresh_after_days=int(_get("REFRESH_AFTER_DAYS", "7")),
        refresh_max_count=int(_get("REFRESH_MAX_COUNT", "3")),
        auto_submit=_get("AUTO_SUBMIT", "false").lower() == "true",
        magic_link_timeout=int(_get("MAGIC_LINK_TIMEOUT_SECONDS", "300")),
        analytics_interval_hours=int(_get("ANALYTICS_INTERVAL_HOURS", "24")),
        daemon_poll_seconds=int(_get("DAEMON_POLL_SECONDS", "30")),
    )


cfg = load_config()
