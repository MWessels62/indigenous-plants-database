"""Polite HTTP fetching: honest user agent, per-host rate limit, disk cache.

- Identifies itself honestly (no browser impersonation).
- Waits at least MIN_DELAY seconds between requests to the same host
  (10 s, matching PlantZAfrica's robots.txt Crawl-delay; applied to all).
- Caches every page under .cache/ so re-runs don't re-fetch.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from urllib.parse import urlparse

import requests

USER_AGENT = ("indigenous-plants-database/0.1 "
              "(personal garden research; max 1 request per 10s)")
MIN_DELAY = 10.0
CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache" / "http"

_last_request: dict[str, float] = {}


class FetchError(RuntimeError):
    pass


def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode()).hexdigest()[:24]
    return CACHE_DIR / urlparse(url).netloc / f"{digest}.html"


def fetch(url: str, *, use_cache: bool = True, timeout: int = 30) -> str:
    """Return the page body for url, from cache when available."""
    path = _cache_path(url)
    if use_cache and path.exists():
        return path.read_text(encoding="utf-8")

    host = urlparse(url).netloc
    wait = MIN_DELAY - (time.monotonic() - _last_request.get(host, -1e9))
    if wait > 0:
        time.sleep(wait)
    try:
        resp = requests.get(url, headers={"User-Agent": USER_AGENT},
                            timeout=timeout)
    finally:
        _last_request[host] = time.monotonic()
    if resp.status_code != 200:
        raise FetchError(f"{url} returned HTTP {resp.status_code}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(resp.text, encoding="utf-8")
    return resp.text
