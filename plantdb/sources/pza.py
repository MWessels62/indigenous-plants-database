"""SANBI PlantZAfrica (pza.sanbi.org) - priority 1 reference.

Plant pages live at https://pza.sanbi.org/<genus>-<species>. The site's
own search pages are disallowed in robots.txt, so pages are located by
slug (botanical name, then each synonym), never by searching the site.
"""

from __future__ import annotations

import html as htmllib
import re

from .http import FetchError, fetch

BASE = "https://pza.sanbi.org/"

SECTION_KEYS = {
    "Introduction": "introduction",
    "Description": "description",
    "Conservation Status": "conservation",
    "Distribution description": "distribution",
    "Distribution and habitat": "distribution",
    "History": "history",
    "Ecology": "ecology",
    "Use": "uses",
    "Uses": "uses",
    "Grow": "growing",
    "References": "references",
    "Commercially grown": "commercial",
    "Credits": "credits",
}
ATTRIBUTE_KEYS = ["Plant Type", "SA Distribution", "Soil type",
                  "Flowering season", "PH", "Flower colour", "Aspect",
                  "Gardening skill"]


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def _lines(page: str) -> list[str]:
    body = page[page.find("<body"):]
    body = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "",
                  body, flags=re.S)
    body = re.sub(r"<h\d[^>]*>", "\n## ", body)
    body = re.sub(r"<[^>]+>", "\n", body)
    return [l.strip() for l in htmllib.unescape(body).split("\n") if l.strip()]


def parse(page: str, url: str) -> dict:
    lines = _lines(page)
    facts: dict = {"source": "pza", "url": url, "sections": {},
                   "attributes": {}, "special_features": []}

    def after(label: str) -> str:
        for i, line in enumerate(lines):
            if line == label and i + 1 < len(lines):
                return lines[i + 1]
        return ""

    facts["family"] = after("Family:")
    facts["common_names"] = after("Common names:")
    facts["sa_tree_no"] = after("SA Tree No:")

    # Text sections: a line equal to a known key (often after a bare "##").
    current = None
    for line in lines:
        if line.startswith("##"):
            title = line[2:].strip()
            if title in ("Plant Attributes:", "Special Features:",
                         "Horticultural zones"):
                current = None
            continue
        if line in SECTION_KEYS:
            current = SECTION_KEYS[line]
            facts["sections"].setdefault(current, [])
            continue
        if current:
            facts["sections"][current].append(line)
    for k, v in facts["sections"].items():
        facts["sections"][k] = re.sub(r"\s+", " ", " ".join(v)).strip()

    for key in ATTRIBUTE_KEYS:
        val = after(key + ":")
        if val and not val.endswith(":"):
            facts["attributes"][key] = [x.strip() for x in val.split(",")]
    facts["special_features"] = [htmllib.unescape(s).strip() for s in re.findall(
        r'<div class="feature-item">.*?<span>(.*?)</span>', page, flags=re.S)]
    # Horticultural zones: <h4>Zone N ...</h4> items under the "Horticultural
    # zones" heading (Zone 4 = summer rainfall Karoo and Highveld, frost).
    block = re.search(r"Horticultural zones</h3>(.*?)(?:<h3|$)", page, flags=re.S)
    facts["zones"] = [re.sub(r"\s+", " ", htmllib.unescape(z)).strip() for z in
                      re.findall(r"<h4>\s*(Zone \d+[^<]*)</h4>", block.group(1))
                      ] if block else []
    title = re.search(r"<title>(.*?)\s*\|", page, flags=re.S)
    facts["page_title"] = title.group(1).strip() if title else ""
    return facts


def get(name: str, synonyms: list[str] | None = None) -> dict | None:
    """Fetch and parse the PlantZAfrica page for a plant, if one exists."""
    for candidate in [name, *(synonyms or [])]:
        url = BASE + slug(candidate)
        try:
            page = fetch(url)
        except FetchError as exc:
            if not exc.missing:
                raise
            continue
        if "Plant Attributes" not in page and "Family:" not in page:
            continue
        facts = parse(page, url)
        facts["matched_name"] = candidate
        return facts
    return None
