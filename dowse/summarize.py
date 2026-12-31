"""Beginner-friendly brief per tool, from any OpenAI-compatible endpoint."""

from __future__ import annotations

import os

from . import http

PROMPT = (
    "Tool: {name}\nURL: {url}\nDescription: {description}\nCategory: {category}\n\n"
    "Explain this to a student who has never seen it. Plain language, no jargon.\n"
    "Answer in exactly five lines, no bullets, no headings, no markdown:\n"
    "1. What it is, one simple sentence.\n"
    "2. Two concrete things you can do with it.\n"
    "3. One advantage.\n"
    "4. One disadvantage or limitation.\n"
    "5. Legal status only - official, grey area, or commercial."
)


def available(config: dict) -> bool:
    """True when an endpoint, a model and a key are all present."""
    llm = config["llm"]
    if not llm.get("enabled", True):
        return False
    if not llm.get("base_url") or not llm.get("model"):
        return False
    return bool(os.environ.get(llm.get("api_key_env", ""), "").strip())


def summarize(config: dict, item: dict) -> str:
    llm = config["llm"]
    if not available(config):
        return "(no LLM configured, summary skipped)"

    key = os.environ[llm["api_key_env"]].strip()
    prompt = PROMPT.format(
        name=item["name"],
        url=item["url"],
        description=item["description"] or "-",
        category=item["category"],
    )
    payload = {
        "model": llm["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }
    try:
        reply = http.post_json(
            llm["base_url"].rstrip("/") + "/chat/completions",
            payload,
            {"Authorization": f"Bearer {key}"},
        )
        return reply["choices"][0]["message"]["content"].strip()  # type: ignore[index]
    except Exception as exc:
        return f"(summary failed: {exc})"
