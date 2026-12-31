"""Source collectors. Each returns plain dicts; ranking happens later."""

from __future__ import annotations

from . import github, hackernews, lobsters


def collect(config: dict, now, queries: list[str] | None = None) -> list[dict]:
    """Collect a pool. With queries, only the explicit search runs."""
    pool: list[dict] = []
    seen_urls: set[str] = set()

    def add(items: list[dict]) -> None:
        for item in items:
            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])
                pool.append(item)

    add(github.collect(config, now, queries))
    if queries:
        return pool
    if config["sources"]["hackernews"]:
        add(hackernews.collect(config, now))
    if config["sources"]["lobsters"]:
        add(lobsters.collect(config, now))
    return pool
