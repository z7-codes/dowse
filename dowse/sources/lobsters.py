"""Lobsters hottest stories that link to a GitHub repository."""

from __future__ import annotations

from datetime import datetime

from .. import http
from .naming import repo_name

API = "https://lobste.rs/hottest.json"


def collect(config: dict, now: datetime) -> list[dict]:
    try:
        payload = http.get_json(API)
    except Exception as exc:
        print(f"  ! lobsters: {exc}")
        return []

    items: list[dict] = []
    for story in payload:  # type: ignore[union-attr]
        url = story.get("url") or ""
        if "github.com" not in url:
            continue
        items.append(
            {
                "source": "lobsters",
                "category": "lobsters",
                "name": repo_name(url),
                "url": url,
                "description": (story.get("title") or "")[:120],
                "stars": 0,
                "created": now.date(),
                "boost": 2.0,
                "archived": False,
                "fork": False,
            }
        )
    return items
