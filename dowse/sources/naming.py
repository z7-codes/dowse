"""Clean display names and stable keys for feed items."""

from __future__ import annotations


def repo_name(url: str) -> str:
    """Return owner/repo for a GitHub URL, otherwise the URL itself."""
    if "github.com" not in url:
        return url
    parts = [part for part in url.rstrip("/").split("/") if part]
    if len(parts) < 2:
        return url
    return f"{parts[-2]}/{parts[-1].removesuffix('.git')}"


def repo_key(url: str) -> str:
    """Stable identity for a repository, ignoring scheme, www, case and .git."""
    key = url.strip().lower()
    for prefix in ("https://", "http://"):
        if key.startswith(prefix):
            key = key[len(prefix) :]
    if key.startswith("www."):
        key = key[4:]
    key = key.rstrip("/")
    if key.endswith(".git"):
        key = key[:-4]
    return key
