"""SQLite history of reported URLs and written reports."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone

from .config import DATA_DIR

DB_PATH = os.path.join(DATA_DIR, "dowse.db")


def connect() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.execute("CREATE TABLE IF NOT EXISTS seen (url TEXT PRIMARY KEY, ts TEXT NOT NULL)")
    connection.execute(
        "CREATE TABLE IF NOT EXISTS reports (path TEXT PRIMARY KEY, ts TEXT NOT NULL, found INTEGER)"
    )
    connection.commit()
    return connection


def is_seen(connection: sqlite3.Connection, url: str) -> bool:
    return connection.execute("SELECT 1 FROM seen WHERE url = ?", (url,)).fetchone() is not None


def mark_seen(connection: sqlite3.Connection, url: str) -> None:
    connection.execute(
        "INSERT OR IGNORE INTO seen VALUES (?, ?)", (url, datetime.now(timezone.utc).isoformat())
    )


def record_report(connection: sqlite3.Connection, path: str, found: int) -> None:
    connection.execute(
        "INSERT OR IGNORE INTO reports VALUES (?, ?, ?)",
        (path, datetime.now(timezone.utc).isoformat(), found),
    )
    connection.commit()


def history(connection: sqlite3.Connection, limit: int = 20) -> list[tuple[str, str, int]]:
    return connection.execute(
        "SELECT path, ts, found FROM reports ORDER BY ts DESC LIMIT ?", (limit,)
    ).fetchall()


def prune(connection: sqlite3.Connection) -> int:
    cursor = connection.execute("DELETE FROM seen")
    connection.commit()
    return cursor.rowcount
