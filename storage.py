"""SQLite storage for ClipStack."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any


def default_database_path() -> Path:
    """Return a per-user data location (never the project folder)."""
    base = os.environ.get("LOCALAPPDATA")
    if base:
        root = Path(base)
    else:
        root = Path.home() / ".local" / "share"
    folder = root / "ClipStack"
    folder.mkdir(parents=True, exist_ok=True)
    return folder / "clipstack.sqlite3"


class ClipStore:
    def __init__(self, database_path: str | Path | None = None) -> None:
        self.database_path = Path(database_path) if database_path else default_database_path()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS clips (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'General',
                    is_favorite INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_clips_created_at ON clips(created_at DESC)"
            )

    def add(self, content: str, category: str = "General") -> int | None:
        cleaned = content.strip()
        if not cleaned:
            return None
        category = (category or "General").strip()[:40] or "General"
        with self._connect() as connection:
            latest = connection.execute(
                "SELECT content FROM clips ORDER BY id DESC LIMIT 1"
            ).fetchone()
            # Avoid filling the history with repeated clipboard polling results.
            if latest and latest["content"] == cleaned:
                return None
            cursor = connection.execute(
                "INSERT INTO clips(content, category, created_at) VALUES (?, ?, ?)",
                (cleaned, category, datetime.now().astimezone().isoformat(timespec="seconds")),
            )
            return int(cursor.lastrowid)

    def list(self, query: str = "", mode: str = "all") -> list[dict[str, Any]]:
        conditions: list[str] = []
        parameters: list[Any] = []
        if query.strip():
            conditions.append("content LIKE ?")
            parameters.append(f"%{query.strip()}%")
        if mode == "favorites":
            conditions.append("is_favorite = 1")
        elif mode == "today":
            conditions.append("date(created_at) = date('now', 'localtime')")
        elif mode.startswith("category:"):
            conditions.append("category = ?")
            parameters.append(mode.split(":", 1)[1])
        where = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        with self._connect() as connection:
            rows = connection.execute(
                f"SELECT id, content, category, is_favorite, created_at FROM clips {where} ORDER BY id DESC",
                parameters,
            ).fetchall()
        return [dict(row) for row in rows]

    def get(self, clip_id: int) -> dict[str, Any] | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, content, category, is_favorite, created_at FROM clips WHERE id = ?",
                (clip_id,),
            ).fetchone()
        return dict(row) if row else None

    def set_favorite(self, clip_id: int, is_favorite: bool) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE clips SET is_favorite = ? WHERE id = ?",
                (int(is_favorite), clip_id),
            )

    def set_category(self, clip_id: int, category: str) -> None:
        category = (category or "General").strip()[:40] or "General"
        with self._connect() as connection:
            connection.execute(
                "UPDATE clips SET category = ? WHERE id = ?",
                (category, clip_id),
            )

    def delete(self, clip_id: int) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM clips WHERE id = ?", (clip_id,))

    def clear(self) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM clips")

    def categories(self) -> list[str]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT DISTINCT category FROM clips ORDER BY category COLLATE NOCASE"
            ).fetchall()
        return [str(row[0]) for row in rows]
