"""SANBI Red List of South African Plants (redlist.sanbi.org).

Species pages: species.php?species=<genus id>-<number>
Genus pages:   genus.php?genus=<genus id>  (lists every taxon in the genus)

A candidate URL (from a web search) is only used if the page's own taxon
name matches the plant. Otherwise the genus page is searched for an exact
match. Nothing is inferred: no match means "Unknown".
"""

from __future__ import annotations

import html as htmllib
import re

from .http import FetchError, fetch

BASE = "https://redlist.sanbi.org/"
CATEGORIES = ["Critically Endangered", "Extinct in the Wild", "Extinct",
              "Endangered", "Vulnerable", "Near Threatened", "Critically Rare",
              "Rare", "Declining", "Data Deficient - Insufficient Information",
              "Data Deficient - Taxonomically Problematic", "Least Concern",
              "Not Evaluated"]
SHEET_VALUE = {"Data Deficient - Insufficient Information": "Data Deficient (DDD)",
               "Data Deficient - Taxonomically Problematic": "Data Deficient (DDT)"}


def _lines(page: str) -> list[str]:
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    body = re.sub(r"<[^>]+>", "\n", body)
    return [re.sub(r"\s+", " ", l).strip()
            for l in htmllib.unescape(body).split("\n") if l.strip()]


def _norm(name: str) -> str:
    return re.sub(r"[^a-z ]", "", name.lower()).strip()


def page_taxon(page: str) -> str:
    """The italic taxon name shown at the top of a species page."""
    m = re.search(r"<h\d[^>]*>\s*(?:<i>|<em>)?\s*([A-Z][a-z]+ [a-z-]+(?: (?:subsp\.|var\.) [a-z-]+)?)",
                  page)
    return m.group(1) if m else ""


def matches(page: str, name: str) -> bool:
    text = " ".join(_lines(page))[:3000].lower()
    return _norm(name) in _norm(text)


def find_in_genus(genus_page: str, name: str) -> str | None:
    """Return the species URL for an exact taxon (species level preferred)."""
    links = re.findall(r'href="(species\.php\?species=[^"]+)"[^>]*>(.*?)</a>',
                       genus_page, flags=re.S)
    want = _norm(name)
    exact = [u for u, label in links
             if _norm(re.sub(r"<[^>]+>", " ", htmllib.unescape(label))) .startswith(want)]
    if not exact:
        return None
    # Prefer the shortest label = species rather than a subspecies.
    exact.sort(key=len)
    return BASE + exact[0]


def parse(page: str, url: str) -> dict:
    lines = _lines(page)
    text = " ".join(lines)
    facts: dict = {"source": "redlist", "url": url, "taxon": page_taxon(page)}
    status = ""
    for i, line in enumerate(lines):
        if line.lower().startswith("national status") or line == "Status":
            window = " ".join(lines[i:i + 4])
            status = next((c for c in CATEGORIES if c in window), "")
            if status:
                break
    facts["status_basis"] = "status label" if status else ""
    if not status:
        status = next((c for c in CATEGORIES if c in text), "")
        facts["status_basis"] = "page text (review)" if status else ""
    facts["status"] = SHEET_VALUE.get(status, status)

    def after(label: str) -> str:
        for i, line in enumerate(lines):
            if line.rstrip(":").lower() == label.lower() and i + 1 < len(lines):
                return lines[i + 1]
        return ""

    facts["provinces"] = after("Provincial distribution")
    facts["endemism"] = next((l for l in lines if "endemic to South Africa" in l), "")
    facts["habitat"] = after("Habitat")
    facts["major_habitats"] = after("Major habitats")
    facts["synonyms"] = after("Synonyms")
    facts["common_names"] = after("Common names")
    facts["assessment_date"] = after("Assessment Date")
    facts["population_trend"] = after("Population trend")
    return facts


def get(name: str, candidate_url: str | None,
        synonyms: list[str] | None = None) -> dict | None:
    """Resolve and parse the Red List page for name (or one of its synonyms,
    since the Red List may still use an older name). None if not found."""
    names = [name, *(synonyms or [])]

    def first_match(page: str) -> str | None:
        return next((n for n in names if matches(page, n)), None)

    def from_genus(genus_url: str) -> dict | None:
        gpage = fetch(genus_url)
        for n in names:
            url = find_in_genus(gpage, n)
            if url:
                page = fetch(url)
                if first_match(page):
                    facts = parse(page, url)
                    facts["matched_name"] = n
                    return facts
        return None

    if not candidate_url:
        return None
    try:
        if "genus.php" in candidate_url:
            return from_genus(candidate_url)
        page = fetch(candidate_url)
        n = first_match(page)
        if n:
            facts = parse(page, candidate_url)
            facts["matched_name"] = n
            return facts
        genus = re.search(r"species=(\d+)-", candidate_url)
        if genus:
            return from_genus(f"{BASE}genus.php?genus={genus.group(1)}")
    except FetchError:
        pass
    return None
