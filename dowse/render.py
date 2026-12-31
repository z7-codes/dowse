"""Terminal and markdown output."""

from __future__ import annotations

import os
from datetime import datetime

DIM = "\033[2m"
BOLD = "\033[1m"
CYAN = "\033[36m"
RESET = "\033[0m"

LABELS = ("What it is", "What you can do", "Advantage", "Limitation", "Legal")


def _colour() -> bool:
    return os.isatty(1) and os.environ.get("NO_COLOR") is None


def _lines(summary: str) -> list[str]:
    return [line.strip() for line in summary.splitlines() if line.strip()]


def terminal(items: list[dict], summaries: list[str]) -> None:
    colour = _colour()
    for index, (item, summary) in enumerate(zip(items, summaries), start=1):
        head = f"[{index}] {item['category']}"
        if item.get("stars"):
            head += f"  {item['stars']} stars"
        if colour:
            print(f"{CYAN}{BOLD}{head}{RESET}")
            print(f"{DIM}{item['url']}{RESET}")
        else:
            print(head)
            print(item["url"])
        for line in _lines(summary):
            print(f"  {line}")
        print()


def markdown(items: list[dict], summaries: list[str], now: datetime, title: str = "") -> str:
    heading = f"# dowse report {now:%Y-%m-%d %H:%M}"
    if title:
        heading += f" — {title}"
    lines = [heading, ""]
    for item, summary in zip(items, summaries):
        stars = f" · {item['stars']} stars" if item.get("stars") else ""
        lines.append(f"## [{item['name']}]({item['url']})")
        lines.append(f"`{item['category']}` · `{item['source']}`{stars}")
        lines.append("")
        for label, line in zip(LABELS, _lines(summary)):
            lines.append(f"- **{label}:** {line}")
        lines.append("")
    return "\n".join(lines)


def write(report_dir: str, body: str, now: datetime) -> str:
    path = os.path.join(report_dir, f"{now:%Y-%m-%d_%H%M%S}.md")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return path
