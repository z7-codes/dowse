"""Clean display names for feed items."""

from __future__ import annotations


def repo_name(url: str) -> str:
    """Return owner/repo for a GitHub URL, otherwise the URL itself."""
    if "github.com" not in url:
        return url
    parts = [part for part in url.rstrip("/").split("/") if part]
    if len(parts) < 2:
        return url
    return f"{parts[-2]}/{parts[-1].removesuffix('.git')}"
