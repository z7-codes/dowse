"""Source collectors. Each returns plain dicts; ranking happens later."""

from __future__ import annotations

from . import github, hackernews, lobsters
from .naming import repo_key


def collect(config: dict, now, queries: list[str] | None = None) -> list[dict]:
    """Collect a pool.

    Explicit queries and a non-default pack both run GitHub only, because the
    generic feeds do not know which pack is active.
    """
    pool: list[dict] = []
    seen_keys: set[str] = set()

    def add(items: list[dict]) -> None:
        for item in items:
            key = repo_key(item["url"])
            if key not in seen_keys:
                seen_keys.add(key)
                pool.append(item)

    add(github.collect(config, now, queries))

    feeds = not queries and config["sources"].get("pack", "all") == "all"
    if not feeds:
        return pool

    if config["sources"]["hackernews"]:
        add(hackernews.collect(config, now))
    if config["sources"]["lobsters"]:
        add(lobsters.collect(config, now))
    return pool
