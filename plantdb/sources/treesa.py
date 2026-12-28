"""Tree SA (treesa.org) - The Trees of Southern Africa, by David Becking.

Decision R08: used for trees only, for thorns, invasive roots and spread,
from the "General Info - summary" paragraph that opens each species page
(e.g. "This thornless Tree ... is usually up to 10m high with non-aggressive
roots"). Pages are at https://treesa.org/<genus>-<species>/.
"""

from __future__ import annotations

import re

from .http import FetchError, fetch
from .witkoppen import text_of

BASE = "https://treesa.org/"


def slug(name: str) -> str:
    return "-".join(name.lower().split()[:2])


def parse(page: str, url: str) -> dict:
    t = text_of(page)
    m = re.search(r"General Info\s*[–-]?\s*(?:summary|Summary)?\s*(.*?)(?:\s+Description\s|$)", t)
    summary = (m.group(1) if m else "")[:900].strip()
    title = re.search(r"<title>(.*?)\s*\|", page, re.S)
    return {"source": "treesa", "url": url, "summary": summary,
            "title": title.group(1).strip() if title else ""}


def get(name: str, synonyms: list[str] | None = None) -> dict | None:
    for cand in [name, *(synonyms or [])]:
        url = BASE + slug(cand) + "/"
        try:
            page = fetch(url)
        except FetchError as exc:
            if not exc.missing:
                raise
            continue
        facts = parse(page, url)
        # the page must be about this plant, not a redirect or search page
        if not re.search(re.escape(cand.split()[0]), facts["title"] + " " + facts["summary"][:200], re.I):
            continue
        facts["matched_name"] = cand
        return facts
    return None
