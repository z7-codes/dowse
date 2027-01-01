"""GitHub repository search across rotated topics, keywords or explicit queries."""

from __future__ import annotations

import os
import time
import urllib.parse
from datetime import date, datetime, timedelta

from .. import http

API = "https://api.github.com/search/repositories"
MAX_QUERIES = 3


def rotate(values: list[str], count: int, now: datetime) -> list[str]:
    """Deterministic daily slice so a run stays inside the rate limit."""
    if not values:
        return []
    if len(values) <= count:
        return list(values)
    offset = now.toordinal() % len(values)
    return [values[(offset + index) % len(values)] for index in range(count)]


def _item(raw: dict, category: str) -> dict:
    return {
        "source": "github",
        "category": category,
        "name": raw["full_name"],
        "url": raw["html_url"],
        "description": raw.get("description") or "",
        "stars": raw.get("stargazers_count", 0),
        "created": date.fromisoformat(raw["created_at"][:10]),
        "pushed": date.fromisoformat(raw["pushed_at"][:10]),
        "boost": 0.0,
        "archived": bool(raw.get("archived")),
        "fork": bool(raw.get("fork")),
    }


def _pairs(config: dict, now: datetime, queries: list[str] | None, since: str) -> list[tuple[str, str]]:
    """Search terms to run, either explicit or rotated from the config."""
    if queries:
        return [(f"{word} pushed:>{since}", "search") for word in queries[:MAX_QUERIES]]

    topics = rotate(config["sources"]["topics"], config["sources"]["per_run_topics"], now)
    keywords = rotate(config["sources"]["keywords"], config["sources"]["per_run_keywords"], now)
    pairs = [(f"topic:{topic} pushed:>{since}", topic) for topic in topics]
    pairs += [(f"{word} pushed:>{since}", "keyword") for keyword in keywords]
    return pairs


def _search(query: str, headers: dict) -> dict | None:
    """Run one query, retrying without the date filter when it comes back empty."""
    for candidate in (query, query.rsplit(" pushed:", 1)[0]):
        params = urllib.parse.urlencode({"q": candidate, "sort": "updated", "per_page": 20})
        try:
            payload = http.get_json(f"{API}?{params}", headers=headers)
        except Exception as exc:
            print(f"  ! github: {exc}")
            return None
        if payload.get("items"):  # type: ignore[union-attr]
            return payload  # type: ignore[return-value]
    return None


def collect(config: dict, now: datetime, queries: list[str] | None = None) -> list[dict]:
    token = os.environ.get(config["github"]["token_env"], "").strip()
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    since = (now.date() - timedelta(days=config["github"]["lookback_days"])).isoformat()

    items: list[dict] = []
    for query, category in _pairs(config, now, queries, since):
        payload = _search(query, headers)
        if not payload:
            continue
        for raw in payload.get("items", []):
            items.append(_item(raw, category))
        time.sleep(1.2)
    return items
