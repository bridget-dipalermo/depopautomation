"""
SQLite-backed job state tracker.
Prevents double-posting and makes the pipeline resumable after crashes.
"""

import json
import sqlite3
from datetime import datetime, timezone, timedelta
from pathlib import Path

from depop_autolist.grouper import PhotoGroup
from depop_autolist.analyzer import ListingData

STATUS_PENDING   = "pending"
STATUS_ANALYZED  = "analyzed"
STATUS_POSTED    = "posted"
STATUS_FAILED    = "failed"
STATUS_SKIPPED   = "skipped"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class StateDB:
    def __init__(self, db_path: Path):
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._migrate()

    def _migrate(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                group_id            TEXT PRIMARY KEY,
                photo_paths         TEXT,
                status              TEXT DEFAULT 'pending',
                title               TEXT,
                brand               TEXT,
                category            TEXT,
                color               TEXT,
                size                TEXT,
                condition           TEXT,
                description         TEXT,
                price_usd           INTEGER,
                confidence          REAL,
                listing_data        TEXT,
                depop_url           TEXT,
                created_at          TEXT,
                analyzed_at         TEXT,
                posted_at           TEXT,
                error               TEXT,
                cover_photo_index   INTEGER DEFAULT 0,
                hashtags            TEXT,
                market_data         TEXT,
                optimized_at        TEXT
            )
        """)
        # Add new columns to existing DBs that predate this schema
        for col, definition in [
            ("color",             "TEXT"),
            ("cover_photo_index", "INTEGER DEFAULT 0"),
            ("hashtags",          "TEXT"),
            ("market_data",       "TEXT"),
            ("optimized_at",      "TEXT"),
            ("refresh_count",     "INTEGER DEFAULT 0"),
            ("last_refreshed_at", "TEXT"),
            ("views",             "INTEGER"),
            ("likes",             "INTEGER"),
            ("days_to_sell",      "INTEGER"),
        ]:
            try:
                self.conn.execute(f"ALTER TABLE listings ADD COLUMN {col} {definition}")
            except Exception:
                pass  # column already exists
        self.conn.commit()

    def upsert_group(self, group: PhotoGroup):
        """Add a group if not already tracked."""
        existing = self.conn.execute(
            "SELECT group_id, status FROM listings WHERE group_id = ?",
            (group.group_id,)
        ).fetchone()
        if existing:
            return  # already tracked — don't overwrite
        self.conn.execute("""
            INSERT INTO listings (group_id, photo_paths, status, created_at)
            VALUES (?, ?, ?, ?)
        """, (
            group.group_id,
            json.dumps([str(p) for p in group.photos]),
            STATUS_PENDING,
            _now(),
        ))
        self.conn.commit()

    def set_analyzed(self, group_id: str, data: ListingData):
        self.conn.execute("""
            UPDATE listings SET
                status = ?, title = ?, brand = ?, category = ?, color = ?,
                size = ?, condition = ?, description = ?, price_usd = ?,
                confidence = ?, listing_data = ?, cover_photo_index = ?, analyzed_at = ?
            WHERE group_id = ?
        """, (
            STATUS_ANALYZED,
            data.title, data.brand, data.category, data.color,
            data.size, data.condition, data.description, data.price_usd,
            data.confidence, data.raw_response, data.cover_photo_index, _now(),
            group_id,
        ))
        self.conn.commit()

    def set_optimized(self, group_id: str, title: str, description: str, price_usd: int, hashtags: list, market_data: dict):
        self.conn.execute("""
            UPDATE listings SET
                title = ?, description = ?, price_usd = ?,
                hashtags = ?, market_data = ?, optimized_at = ?
            WHERE group_id = ?
        """, (
            title, description, price_usd,
            json.dumps(hashtags), json.dumps(market_data), _now(),
            group_id,
        ))
        self.conn.commit()

    def set_posted(self, group_id: str, depop_url: str):
        self.conn.execute("""
            UPDATE listings SET status = ?, depop_url = ?, posted_at = ?
            WHERE group_id = ?
        """, (STATUS_POSTED, depop_url, _now(), group_id))
        self.conn.commit()

    def set_failed(self, group_id: str, error: str):
        self.conn.execute("""
            UPDATE listings SET status = ?, error = ? WHERE group_id = ?
        """, (STATUS_FAILED, error, group_id))
        self.conn.commit()

    def set_skipped(self, group_id: str):
        self.conn.execute(
            "UPDATE listings SET status = ? WHERE group_id = ?",
            (STATUS_SKIPPED, group_id)
        )
        self.conn.commit()

    def set_refreshed(self, group_id: str):
        self.conn.execute("""
            UPDATE listings SET
                refresh_count = COALESCE(refresh_count, 0) + 1,
                last_refreshed_at = ?
            WHERE group_id = ?
        """, (_now(), group_id))
        self.conn.commit()

    def set_listing_stats(self, group_id: str, views: int | None, likes: int | None):
        self.conn.execute("""
            UPDATE listings SET views = ?, likes = ? WHERE group_id = ?
        """, (views, likes, group_id))
        # If posted and we have enough info, record days_to_sell
        row = self.conn.execute(
            "SELECT posted_at, status FROM listings WHERE group_id = ?", (group_id,)
        ).fetchone()
        if row and row["status"] == "posted" and row["posted_at"]:
            posted = datetime.fromisoformat(row["posted_at"])
            days = (datetime.now(timezone.utc) - posted).days
            self.conn.execute(
                "UPDATE listings SET days_to_sell = ? WHERE group_id = ?",
                (days, group_id)
            )
        self.conn.commit()

    def get_stale_posted(self, min_days: int, max_refreshes: int) -> list[sqlite3.Row]:
        """Return posted listings older than min_days that haven't hit max_refreshes."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=min_days)).isoformat()
        return self.conn.execute("""
            SELECT * FROM listings
            WHERE status = 'posted'
              AND posted_at < ?
              AND COALESCE(refresh_count, 0) < ?
            ORDER BY posted_at
        """, (cutoff, max_refreshes)).fetchall()

    def get_by_status(self, *statuses: str) -> list[sqlite3.Row]:
        placeholders = ",".join("?" * len(statuses))
        return self.conn.execute(
            f"SELECT * FROM listings WHERE status IN ({placeholders}) ORDER BY created_at",
            statuses
        ).fetchall()

    def get_all(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM listings ORDER BY created_at DESC"
        ).fetchall()

    def get(self, group_id: str) -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM listings WHERE group_id = ?", (group_id,)
        ).fetchone()
