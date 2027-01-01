"""Beginner-friendly brief per tool, with provider fallback."""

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


def _providers(config: dict) -> list[dict]:
    """Usable providers in priority order. Empty when none is configured."""
    llm = config["llm"]
    if not llm.get("enabled", True):
        return []

    usable: list[dict] = []
    for provider in llm.get("providers", []):
        if not provider.get("base_url") or not provider.get("model"):
            continue
        if not os.environ.get(provider.get("api_key_env", ""), "").strip():
            continue
        usable.append(provider)

    if not usable and llm.get("base_url") and llm.get("model"):
        if os.environ.get(llm.get("api_key_env", ""), "").strip():
            usable.append(llm)
    return usable


def available(config: dict) -> bool:
    """True when at least one provider has an endpoint, model and key."""
    return bool(_providers(config))


def _call(provider: dict, prompt: str) -> str:
    key = os.environ[provider["api_key_env"]].strip()
    payload = {
        "model": provider["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.3,
    }
    reply = http.post_json(
        provider["base_url"].rstrip("/") + "/chat/completions",
        payload,
        {"Authorization": f"Bearer {key}"},
    )
    return reply["choices"][0]["message"]["content"].strip()  # type: ignore[index]


def summarize(config: dict, item: dict) -> str:
    providers = _providers(config)
    if not providers:
        return "(no LLM configured, summary skipped)"

    prompt = PROMPT.format(
        name=item["name"],
        url=item["url"],
        description=item["description"] or "-",
        category=item["category"],
    )

    last = "unknown error"
    for provider in providers:
        try:
            return _call(provider, prompt)
        except Exception as exc:
            last = f"{provider.get('model', '?')}: {exc}"
    return f"(summary failed: {last})"
