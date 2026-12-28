"""Polite HTTP fetching: per-host rate limit, disk cache, robots.txt rules.

- Identifies itself honestly as this project, except on SANBI hosts (see
  BROWSER_UA_HOSTS) where the site firewall rejects any non-browser client.
  The project owner approved using a standard browser identifier there;
  PlantZAfrica's robots.txt allows plant pages (Crawl-delay: 10), and every
  host's robots.txt is checked before use. Disallowed paths are never requested.
- Reads each host's robots.txt before its first page request and refuses
  any disallowed URL; honours a longer Crawl-delay if one is set.
- Waits at least MIN_DELAY seconds between requests to the same host
  (10 s, matching PlantZAfrica's robots.txt Crawl-delay; applied to all).
- Caches every page under .cache/ so re-runs don't re-fetch.
"""

from __future__ import annotations

import hashlib
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

USER_AGENT = ("indigenous-plants-database/0.1 "
              "(personal garden research; max 1 request per 10s)")
BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/120 Safari/537.36")
BROWSER_UA_HOSTS = {"pza.sanbi.org", "redlist.sanbi.org"}
DISALLOWED_PREFIXES = {"pza.sanbi.org": ("/search", "/plants/search/list",
                                         "/admin", "/user")}
MIN_DELAY = 10.0
CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache" / "http"

_last_request: dict[str, float] = {}
_robots: dict[str, RobotFileParser | None] = {}
_blocked: dict[str, str] = {}   # host -> reason; no further requests this run


# PlantZAfrica answers 403 with this title for a page that is not published.
# That is about one page, not a refusal by the site.
UNPUBLISHED = "Content not yet published"
MISSING_TTL = 30 * 86400   # re-check missing pages after 30 days


class FetchError(RuntimeError):
    """A page could not be fetched. `missing` is True only when the site said
    this page does not exist (404/410) or is not published; anything else
    (refusal, outage, timeout) must never be read as "no page"."""

    def __init__(self, message: str, *, missing: bool = False):
        super().__init__(message)
        self.missing = missing


def _cache_path(url: str) -> Path:
    digest = hashlib.sha256(url.encode()).hexdigest()[:24]
    return CACHE_DIR / urlparse(url).netloc / f"{digest}.html"


def _get(url: str, host: str, agent: str, timeout: int, delay: float) -> requests.Response:
    wait = delay - (time.monotonic() - _last_request.get(host, -1e9))
    if wait > 0:
        time.sleep(wait)
    try:
        return requests.get(url, headers={"User-Agent": agent}, timeout=timeout)
    except requests.RequestException as exc:
        raise FetchError(f"{url}: {type(exc).__name__}") from exc
    finally:
        _last_request[host] = time.monotonic()


def _robots_for(scheme: str, host: str, agent: str, timeout: int) -> RobotFileParser | None:
    """The host's robots.txt rules (fetched once per run, then cached on disk).
    None = no robots.txt (HTTP 404), which means everything is allowed."""
    if host in _robots:
        return _robots[host]
    url = f"{scheme}://{host}/robots.txt"
    path = _cache_path(url)
    if path.exists():
        text = path.read_text(encoding="utf-8")
    else:
        resp = _get(url, host, agent, timeout, MIN_DELAY)
        if resp.status_code == 404:
            _robots[host] = None
            return None
        if resp.status_code != 200:
            _blocked[host] = f"robots.txt returned HTTP {resp.status_code}"
            raise FetchError(f"{url} returned HTTP {resp.status_code}; not fetching from {host}")
        text = resp.text
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    rp = RobotFileParser()
    rp.parse(text.splitlines())
    _robots[host] = rp
    return rp


def fetch(url: str, *, use_cache: bool = True, timeout: int = 30) -> str:
    """Return the page body for url, from cache when available."""
    path = _cache_path(url)
    if use_cache and path.exists():
        return path.read_text(encoding="utf-8")
    marker = path.with_suffix(".missing")
    if use_cache and marker.exists() and time.time() - marker.stat().st_mtime < MISSING_TTL:
        raise FetchError(f"{url}: {marker.read_text()} (cached)", missing=True)

    parsed = urlparse(url)
    host = parsed.netloc
    if host in _blocked:
        raise FetchError(f"{host} skipped for this run: {_blocked[host]}")
    if parsed.path.startswith(DISALLOWED_PREFIXES.get(host, ("\0",))):
        raise FetchError(f"{url} is disallowed by robots.txt")
    agent = BROWSER_UA if host in BROWSER_UA_HOSTS else USER_AGENT
    rp = _robots_for(parsed.scheme, host, agent, timeout)
    delay = MIN_DELAY
    if rp is not None:
        # Rules are checked for this project's own name and for "*".
        if not (rp.can_fetch(USER_AGENT, url) and rp.can_fetch("*", url)):
            raise FetchError(f"{url} is disallowed by {host}/robots.txt")
        delay = max(MIN_DELAY, float(rp.crawl_delay("*") or 0))
    resp = _get(url, host, agent, timeout, delay)
    unpublished = resp.status_code == 403 and UNPUBLISHED in resp.text
    if resp.status_code in (404, 410) or unpublished:
        reason = UNPUBLISHED if unpublished else f"HTTP {resp.status_code}"
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(reason)
        raise FetchError(f"{url}: {reason}", missing=True)
    if resp.status_code in (403, 429, 503):
        # Refused or overloaded: stop asking this host for the rest of the run.
        _blocked[host] = f"HTTP {resp.status_code} on {url}"
    if resp.status_code != 200:
        raise FetchError(f"{url} returned HTTP {resp.status_code}")

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(resp.text, encoding="utf-8")
    return resp.text


def fetch_bytes(url: str, *, timeout: int = 60) -> bytes:
    """Binary download (e.g. a PDF) under the same rules as fetch():
    robots.txt, per-host delay, honest identifier, block on refusal.
    Cached as <digest>.bin next to the HTML cache."""
    path = _cache_path(url).with_suffix(".bin")
    if path.exists():
        return path.read_bytes()
    parsed = urlparse(url)
    host = parsed.netloc
    if host in _blocked:
        raise FetchError(f"{host} skipped for this run: {_blocked[host]}")
    agent = BROWSER_UA if host in BROWSER_UA_HOSTS else USER_AGENT
    rp = _robots_for(parsed.scheme, host, agent, timeout)
    delay = MIN_DELAY
    if rp is not None:
        if not (rp.can_fetch(USER_AGENT, url) and rp.can_fetch("*", url)):
            raise FetchError(f"{url} is disallowed by {host}/robots.txt")
        delay = max(MIN_DELAY, float(rp.crawl_delay("*") or 0))
    resp = _get(url, host, agent, timeout, delay)
    if resp.status_code in (403, 429, 503):
        _blocked[host] = f"HTTP {resp.status_code} on {url}"
    if resp.status_code != 200:
        raise FetchError(f"{url} returned HTTP {resp.status_code}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(resp.content)
    return resp.content
