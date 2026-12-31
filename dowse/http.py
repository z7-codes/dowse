"""HTTP helpers with a real user agent, timeouts and bounded retries."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

USER_AGENT = "dowse/1.0 (+https://github.com/z7-codes/dowse)"
RETRY_STATUS = frozenset({403, 429, 500, 502, 503, 504})


def _request(request: urllib.request.Request, timeout: float, retries: int) -> bytes:
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return response.read()
        except urllib.error.HTTPError as exc:
            last = exc
            if exc.code in RETRY_STATUS and attempt < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as exc:
            last = exc
            if attempt < retries:
                time.sleep(1.0 + attempt)
                continue
            raise
    raise last  # pragma: no cover


def _headers(extra: dict | None) -> dict:
    headers = {"User-Agent": USER_AGENT}
    if extra:
        headers.update(extra)
    return headers


def get_text(url: str, headers: dict | None = None, timeout: float = 25, retries: int = 2) -> str:
    request = urllib.request.Request(url, headers=_headers(headers))
    return _request(request, timeout, retries).decode("utf-8", "replace")


def get_json(url: str, headers: dict | None = None, timeout: float = 25, retries: int = 2) -> object:
    return json.loads(get_text(url, headers, timeout, retries))


def post_json(
    url: str,
    payload: dict,
    headers: dict | None = None,
    timeout: float = 60,
    retries: int = 1,
) -> object:
    merged = _headers(headers)
    merged["Content-Type"] = "application/json"
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"), headers=merged, method="POST"
    )
    return json.loads(_request(request, timeout, retries).decode("utf-8", "replace"))
