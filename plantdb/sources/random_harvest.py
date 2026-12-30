"""Random Harvest Indigenous Nursery (Muldersdrift, Gauteng).

Two jobs:
1. build_index(): one listing page per letter (A-Z, 100 plants per page)
   -> {"Searsia lancea": {"id": 95, "url": ...}, ...}, saved to
   data/source_index/random_harvest.json. About 26 requests, cached.
2. parse_detail(html): turn one plant page into structured "facts"
   (attributes, calendar, distribution, text sections) with no
   interpretation. Mapping facts to Sheet values happens in plantdb.mapping.
"""

from __future__ import annotations

import html as htmllib
import json
import re
import string
from pathlib import Path

from .http import FetchError, fetch

BASE = "https://www.randomharvest.co.za"
LIST_URL = BASE + "/South-African-Indigenous-Plants/FilterBy/Alphabet/Showing/{letter}/ps/100"
DETAIL_URL = BASE + "/South-African-Indigenous-Plants/Show-Plant/PlantId/{id}/Plant/{slug}"
INDEX_PATH = Path(__file__).resolve().parents[2] / "data" / "source_index" / "random_harvest.json"

_LINK = re.compile(r"href='(?:https?://[^/']+)?/Default\.aspx\?TabId=67&PlantId=(\d+)&Plant=([^'?]+)")


def _listing_links(page: str) -> dict[str, int]:
    return {slug: int(pid) for pid, slug in _LINK.findall(page)}


SECOND_LETTERS = "abcdefghilmnoprstuvyz"  # letters that follow in plant names


def _index_prefix(prefix: str) -> dict[str, int]:
    """All plants whose name starts with prefix. A listing shows at most 100
    plants and the site only pages via form postbacks (which we avoid), so a
    full page is split into longer prefixes instead."""
    links = _listing_links(fetch(LIST_URL.format(letter=prefix)))
    if len(links) < 100 or len(prefix) >= 3:
        return links
    out: dict[str, int] = {}
    for c in SECOND_LETTERS:
        out.update(_index_prefix(prefix + c))
    return out


def build_index(letters: str = string.ascii_uppercase) -> dict[str, dict]:
    index: dict[str, dict] = {}
    if INDEX_PATH.exists():
        index = json.loads(INDEX_PATH.read_text())
    for letter in letters:
        for slug, pid in _index_prefix(letter).items():
            name = slug.replace("-", " ")
            index[name] = {"id": pid, "url": DETAIL_URL.format(id=pid, slug=slug)}
    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    INDEX_PATH.write_text(json.dumps(dict(sorted(index.items())), indent=1))
    return index


def lookup(name: str, synonyms: list[str] | None = None) -> dict | None:
    """Find a plant in the index by botanical name or any synonym."""
    index = json.loads(INDEX_PATH.read_text()) if INDEX_PATH.exists() else {}
    lowered = {k.lower().strip(): v for k, v in index.items()}
    for candidate in [name, *(synonyms or [])]:
        hit = lowered.get(candidate.lower())
        if hit:
            return {"name": candidate, **hit}
    return None


# ---------------------------------------------------------------------------
# Detail page parsing
# ---------------------------------------------------------------------------
def _text_lines(page: str) -> list[str]:
    body = page[page.find("<body"):]
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", body, flags=re.S)
    body = re.sub(r"<[^>]+>", "\n", body)
    return [l.strip() for l in htmllib.unescape(body).split("\n") if l.strip()]


def _calendar(page: str) -> dict[str, list[str]]:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    out = {}
    for label in ("Flowering", "Fruiting"):
        m = re.search(rf"<th>{label}</th>(.*?)</tr>", page, flags=re.S)
        if m:
            flags = re.findall(r"calD(True|False)", m.group(1))
            out[label.lower()] = [mo for mo, f in zip(months, flags) if f == "True"]
    return out


def _section(lines: list[str], start: str, stops: set[str]) -> list[str]:
    try:
        i = lines.index(start) + 1
    except ValueError:
        return []
    out = []
    for line in lines[i:]:
        if line in stops:
            break
        out.append(line)
    return out


SECTION_TITLES = {"Common Names", "Taxonomy", "Description", "Seeds", "Wildlife",
                  "Uses", "Distribution", "Natural Habitat", "Attributes",
                  "Calendar", "External Links", "Tags", "Subscribe",
                  "Growing", "Planting", "Gardening"}


def parse_detail(page: str, url: str) -> dict:
    lines = _text_lines(page)
    facts: dict = {"source": "random_harvest", "url": url}

    # Common names: pairs of "<names>" then "(<language>)".
    names = _section(lines, "Common Names", SECTION_TITLES)
    common: dict[str, str] = {}
    for value, lang in zip(names, names[1:]):
        if lang.startswith("(") and lang.endswith(")") and not value.startswith("("):
            common[lang.strip("()").strip().lower()] = value
    facts["common_names"] = common

    tax = _section(lines, "Taxonomy", SECTION_TITLES)
    for key in ("Family", "Genus", "Species", "Basionym"):
        if key in tax and tax.index(key) + 1 < len(tax):
            facts[key.lower()] = tax[tax.index(key) + 1]

    desc = _section(lines, "Description", SECTION_TITLES)
    facts["description"] = " ".join(desc)
    size = re.search(r"Size\s*:?\s*([\d.,]+\s*(?:cm|m)?\s*(?:to|-|–)\s*[\d.,]+\s*(?:cm|m)|"
                     r"(?:up to\s*)?[\d.,]+\s*(?:cm|m))", facts["description"], re.I)
    facts["size_text"] = size.group(0) if size else ""

    facts["wildlife"] = " ".join(_section(lines, "Wildlife", SECTION_TITLES))
    facts["uses"] = " ".join(_section(lines, "Uses", SECTION_TITLES))
    dist = " ".join(_section(lines, "Distribution", SECTION_TITLES))
    facts["distribution"] = [d.strip() for d in dist.split(",") if d.strip()]
    facts["natural_habitat"] = " ".join(_section(lines, "Natural Habitat", SECTION_TITLES))

    attrs: dict[str, list[str]] = {}
    block = _section(lines, "Attributes", SECTION_TITLES)
    key = None
    for item in block:
        if item.endswith(":"):
            key = item[:-1].strip()
        elif item != "," and key:
            attrs.setdefault(key, []).append(item)
    facts["attributes"] = attrs
    facts["calendar"] = _calendar(page)
    facts["tags"] = sorted({htmllib.unescape(t).replace("+", " ").strip() for t in
                            re.findall(r"SearchBy=Tag&(?:amp;)?Find=([^'\"&]+)", page)})
    return facts


def get(name: str, synonyms: list[str] | None = None) -> dict | None:
    """Fetch and parse the Random Harvest page for a plant, if listed."""
    hit = lookup(name, synonyms)
    if not hit:
        return None
    try:
        page = fetch(hit["url"])
    except FetchError as exc:
        if not exc.missing:
            raise
        return None                 # listed, but the site says the page no longer exists
    facts = parse_detail(page, hit["url"])
    facts["matched_name"] = hit["name"]
    return facts
