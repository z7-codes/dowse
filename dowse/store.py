"""SQLite history of reported URLs, cached briefs, watches and reports."""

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
    connection.execute("CREATE TABLE IF NOT EXISTS briefs (url TEXT PRIMARY KEY, text TEXT NOT NULL, ts TEXT NOT NULL)")
    connection.execute(
        "CREATE TABLE IF NOT EXISTS reports (path TEXT PRIMARY KEY, ts TEXT NOT NULL, found INTEGER)"
    )
    connection.execute("CREATE TABLE IF NOT EXISTS watches (id INTEGER PRIMARY KEY AUTOINCREMENT, term TEXT UNIQUE NOT NULL, ts TEXT NOT NULL)")
    connection.commit()
    return connection


def is_seen(connection: sqlite3.Connection, url: str) -> bool:
    return connection.execute("SELECT 1 FROM seen WHERE url = ?", (url,)).fetchone() is not None


def mark_seen(connection: sqlite3.Connection, url: str) -> None:
    connection.execute(
        "INSERT OR IGNORE INTO seen VALUES (?, ?)", (url, datetime.now(timezone.utc).isoformat())
    )


def get_brief(connection: sqlite3.Connection, url: str) -> str | None:
    row = connection.execute("SELECT text FROM briefs WHERE url = ?", (url,)).fetchone()
    return row[0] if row else None


def set_brief(connection: sqlite3.Connection, url: str, text: str) -> None:
    connection.execute(
        "INSERT OR REPLACE INTO briefs VALUES (?, ?, ?)",
        (url, text, datetime.now(timezone.utc).isoformat()),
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


def add_watch(connection: sqlite3.Connection, term: str) -> bool:
    """Add a watch term. False when it already exists."""
    try:
        connection.execute(
            "INSERT INTO watches (term, ts) VALUES (?, ?)",
            (term, datetime.now(timezone.utc).isoformat()),
        )
        connection.commit()
        return True
    except sqlite3.IntegrityError:
        return False


def list_watches(connection: sqlite3.Connection) -> list[tuple[int, str]]:
    return connection.execute("SELECT id, term FROM watches ORDER BY id").fetchall()


def remove_watch(connection: sqlite3.Connection, ident: int) -> bool:
    cursor = connection.execute("DELETE FROM watches WHERE id = ?", (ident,))
    connection.commit()
    return cursor.rowcount > 0


def watch_terms(connection: sqlite3.Connection) -> list[str]:
    return [row[0] for row in connection.execute("SELECT term FROM watches ORDER BY id").fetchall()]


def prune(connection: sqlite3.Connection) -> int:
    removed = connection.execute("DELETE FROM seen").rowcount
    connection.execute("DELETE FROM briefs")
    connection.commit()
    return removed
