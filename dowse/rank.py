"""Filtering and scoring. Score rewards stars per day of age, not raw stars."""

from __future__ import annotations

import re
from datetime import datetime

JUNK_NAME = re.compile(
    r"(awesome|curated-list|interview|roadmap|cheatsheet|cheat-sheet|course|tutorial|"
    r"notes|dotfiles|portfolio|website|blog)",
    re.IGNORECASE,
)


def score(item: dict, now: datetime) -> float:
    created = item.get("created")
    age = max(0, (now.date() - created).days) if created else 30
    return item.get("stars", 0) / (age + 10) + item.get("boost", 0.0)


def keep(item: dict, config: dict, now: datetime, seen) -> bool:
    if seen(item["url"]):
        return False
    if item["source"] != "github":
        return True
    if item.get("fork") or item.get("archived"):
        return False
    if item.get("stars", 0) < config["github"]["min_stars"]:
        return False
    if item.get("stars", 0) > config["github"].get("max_stars", 10**9):
        return False

    created = item.get("created")
    if created and (now.date() - created).days > config["github"]["max_age_days"]:
        return False

    pushed = item.get("pushed")
    limit = config["github"].get("max_push_age_days")
    if pushed and limit and (now.date() - pushed).days > limit:
        return False

    if not item.get("description"):
        return False
    return not JUNK_NAME.search(item["name"])


def rank(items: list[dict], config: dict, now: datetime, seen) -> list[dict]:
    kept = [item for item in items if keep(item, config, now, seen)]
    for item in kept:
        item["score"] = score(item, now)
    kept.sort(key=lambda entry: entry["score"], reverse=True)
    return kept
