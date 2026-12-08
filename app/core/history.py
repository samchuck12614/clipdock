"""SQLite download history storage (full UI integration in Phase 3)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.core.settings import get_app_data_dir


@dataclass(slots=True)
class HistoryRecord:
    """A single completed or recorded download entry in SQLite."""

    id: Optional[int]
    url: str
    title: str
    uploader: str
    quality: str
    file_path: str
    thumbnail: str
    filesize: Optional[int]
    downloaded_at: str


class HistoryStore:
    """Lightweight SQLite persistence for download history."""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self._db_path = db_path or (get_app_data_dir() / "history.db")
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path)

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL,
                    title TEXT NOT NULL,
                    uploader TEXT DEFAULT '',
                    quality TEXT DEFAULT '',
                    file_path TEXT NOT NULL,
                    thumbnail TEXT DEFAULT '',
                    filesize INTEGER,
                    downloaded_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add(
        self,
        url: str,
        title: str,
        file_path: str,
        uploader: str = "",
        quality: str = "",
        thumbnail: str = "",
        filesize: Optional[int] = None,
    ) -> int:
        """Insert a history entry and return its row ID."""
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO history (url, title, uploader, quality, file_path, thumbnail, filesize, downloaded_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (url, title, uploader, quality, file_path, thumbnail, filesize, now),
            )
            conn.commit()
            return int(cur.lastrowid or 0)

    def list_all(self, search: str = "") -> list[HistoryRecord]:
        """Return history records newest first, optionally filtered by title/url/uploader."""
        with self._connect() as conn:
            if search.strip():
                pattern = f"%{search.strip()}%"
                rows = conn.execute(
                    """
                    SELECT id, url, title, uploader, quality, file_path, thumbnail, filesize, downloaded_at
                    FROM history
                    WHERE title LIKE ? OR url LIKE ? OR uploader LIKE ?
                    ORDER BY id DESC
                    """,
                    (pattern, pattern, pattern),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT id, url, title, uploader, quality, file_path, thumbnail, filesize, downloaded_at
                    FROM history
                    ORDER BY id DESC
                    """
                ).fetchall()
        return [HistoryRecord(*row) for row in rows]

    def delete(self, record_id: int) -> None:
        """Delete a single history entry by ID."""
        with self._connect() as conn:
            conn.execute("DELETE FROM history WHERE id = ?", (record_id,))
            conn.commit()
