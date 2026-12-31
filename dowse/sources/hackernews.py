"""Hacker News stories that link to a GitHub repository."""

from __future__ import annotations

import urllib.parse
from datetime import datetime

from .. import http
from .naming import repo_name

API = "https://hn.algolia.com/api/v1/search_by_date"
QUERIES = ("security tool", "reverse engineering", "hardware hacking", "firmware")


def collect(config: dict, now: datetime) -> list[dict]:
    items: list[dict] = []
    for query in QUERIES:
        params = urllib.parse.urlencode({"query": query, "tags": "story", "hitsPerPage": 20})
        try:
            payload = http.get_json(f"{API}?{params}")
        except Exception as exc:
            print(f"  ! hackernews: {exc}")
            continue
        for hit in payload.get("hits", []):  # type: ignore[union-attr]
            url = hit.get("url") or ""
            if "github.com" not in url:
                continue
            items.append(
                {
                    "source": "hackernews",
                    "category": "hackernews",
                    "name": repo_name(url),
                    "url": url,
                    "description": (hit.get("title") or "")[:120],
                    "stars": 0,
                    "created": now.date(),
                    "boost": 2.0,
                    "archived": False,
                    "fork": False,
                }
            )
    return items
