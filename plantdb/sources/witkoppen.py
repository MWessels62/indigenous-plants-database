"""Witkoppen Wildflower Nursery (Johannesburg) plant posts.

Source of last resort for the columns the other sources rarely cover
(spread, thorns, roots, maintenance) - decision R06. Each post has labelled
fields such as "Size: 5 - 8m (-14) by 4 - 8m", "Thorns: ...", "Roots: ...",
"Care: ...", "Poisonous: ...".

Caveat (recorded in the decisions log): the site's homepage carries injected
betting-site text and has not been updated since about 2022. The plant posts
themselves (2018-2021) were checked and carry no such text; only plant-post
pages are read.

Index: data/source_index/witkoppen.json, built from the botanical-name list
(one request, cached).
"""

from __future__ import annotations

import html as htmllib
import json
import re
from pathlib import Path

from .http import FetchError, fetch

BASE = "https://witkoppenwildflower.co.za"
INDEX_URL = BASE + "/alphabetical-list-of-plants/"
INDEX_PATH = Path(__file__).resolve().parents[2] / "data" / "source_index" / "witkoppen.json"

LABELS = ["Family", "Sub-Family", "Name Derivation", "Common Names", "SAF Number",
          "Z Number", "Form", "Size", "Flower", "Flowering Months", "Foliage", "Thorns",
          "Fruit", "Bark", "In the Garden", "Soil Needs", "Care", "Cold Hardiness",
          "Water Requirements", "Light Requirements", "Roots", "Birds",
          "Bees & Butterflies", "Butterflies", "Medicinal", "Poisonous",
          "Notes of interest", "Natural Distribution", "Natural Habitat", "Habitat"]


def text_of(page: str) -> str:
    page = re.sub(r"(?s)<(script|style|noscript).*?</\1>", " ", page)
    return re.sub(r"\s+", " ", htmllib.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def build_index() -> dict[str, str]:
    """Botanical name -> post URL, from the site's alphabetical list."""
    page = fetch(INDEX_URL)
    out: dict[str, str] = {}
    for url, label in re.findall(r'<a[^>]+href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', page, re.S):
        name = text_of(label)
        m = re.match(r"([A-Z][a-z]+ [a-z-]+(?: (?:subsp|var)\. [a-z-]+)?)", name)
        if not m or "wp-" in url:
            continue
        full = url if url.startswith("http") else BASE + url
        if "witkoppenwildflower.co.za" in full:
            out.setdefault(m.group(1), full)
        for alt in re.findall(r"=\s*([A-Z][a-z]+ [a-z-]+)", name):  # "(=Acacia caffra)"
            out.setdefault(alt, full)
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    INDEX_PATH.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


def _index() -> dict[str, str]:
    return json.loads(INDEX_PATH.read_text()) if INDEX_PATH.exists() else build_index()


def parse(page: str, url: str) -> dict:
    t = text_of(page)
    pat = r"(?<![A-Za-z])(" + "|".join(re.escape(x) for x in LABELS) + r"):\s"
    hits = list(re.finditer(pat, t))
    fields: dict[str, str] = {}
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(t)
        fields.setdefault(m.group(1), t[m.end():end].strip()[:600])
    title = re.search(r"<title>(.*?)\s*:", page, re.S)
    tags = re.search(r"\b\d{4} \| (.*?)(?:\s[A-Z][a-z]+ [a-z]+ [a-z]+)", t)
    return {"source": "witkoppen", "url": url, "fields": fields,
            "title": title.group(1).strip() if title else "",
            "tags": [x.strip() for x in tags.group(1).split(",")] if tags else []}


def get(name: str, synonyms: list[str] | None = None) -> dict | None:
    idx = _index()
    for cand in [name, *(synonyms or [])]:
        url = idx.get(cand)
        if not url:
            continue
        try:
            page = fetch(url)
        except FetchError as exc:
            if not exc.missing:
                raise
            return None
        facts = parse(page, url)
        facts["matched_name"] = cand
        return facts
    return None
