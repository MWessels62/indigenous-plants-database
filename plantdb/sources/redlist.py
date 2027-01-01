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
    return " ".join(re.sub(r"[^a-z ]", "", name.lower()).split())


def page_taxon(page: str) -> str:
    """The italic taxon name shown at the top of a species page."""
    m = re.search(r"<h\d[^>]*>\s*(?:<i>|<em>)?\s*([A-Z][a-z]+ [a-z-]+(?: (?:subsp\.|var\.) [a-z-]+)?)",
                  page)
    return m.group(1) if m else ""


def matches(page: str, name: str) -> bool:
    text = " ".join(_lines(page))[:3000].lower()
    return _norm(name) in _norm(text)


ABBREV = {"LC": "Least Concern", "NT": "Near Threatened", "VU": "Vulnerable",
          "EN": "Endangered", "CR": "Critically Endangered", "EW": "Extinct in the Wild",
          "EX": "Extinct", "DDD": "Data Deficient (DDD)", "DDT": "Data Deficient (DDT)",
          "Rare": "Rare", "Critically Rare": "Critically Rare", "Declining": "Declining",
          "Not Evaluated": "Not Evaluated", "NE": "Not Evaluated"}
INFRA = re.compile(r"\b(?:(?:subsp|var|f|monstr)\.|forma)\s")


def genus_taxa(genus_page: str, name: str) -> list[dict]:
    """Every taxon in a genus listing whose name starts with `name`:
    [{label, url, status, infraspecific}] (status as shown in the listing)."""
    urls = {}
    for u, label in re.findall(r'href="(species\.php\?species=[^"]+)"[^>]*>(.*?)</a>',
                               genus_page, flags=re.S):
        urls[_norm(re.sub(r"<[^>]+>", " ", htmllib.unescape(label)))] = BASE + u
    lines = _lines(genus_page)
    want = _norm(name)
    out = []
    for i, line in enumerate(lines[:-1]):
        n = _norm(line)
        if re.search(r" [x×] ", line):
            continue  # a hybrid between two species is not the plant asked for
        if n.split()[:2] == want.split()[:2] and n.startswith(want) and lines[i + 1] in ABBREV:
            out.append({"label": line, "url": urls.get(n), "status": ABBREV[lines[i + 1]],
                        "infraspecific": bool(INFRA.search(line))})
    return out


def _core(label: str) -> str:
    """Taxon name without authors: 'Vachellia sieberiana (DC.) Kyal. & Boatwr.
    var. woodii (Burtt Davy) ...' -> 'vachellia sieberiana var woodii'."""
    label = re.sub(r"\([^)]*\)", " ", htmllib.unescape(label))
    toks = label.split()
    keep = toks[:1] + [t for t in toks[1:] if re.fullmatch(r"[a-z][a-z-]*\.?", t)
                       and t not in ("ex", "de", "van", "der", "von", "&")]
    return _norm(" ".join(keep))


def find_in_genus(genus_page: str, name: str) -> str | None:
    """URL of the entry for name, if the genus lists one: the species-level
    entry, or for a subspecies/variety name the matching infraspecific entry
    (authors in the middle of the label are ignored)."""
    if INFRA.search(name + " "):
        base = " ".join(name.split()[:2])
        hit = [t for t in genus_taxa(genus_page, base) if t["url"] and _core(t["label"]) == _core(name)]
        return hit[0]["url"] if hit else None
    sp = [t for t in genus_taxa(genus_page, name) if not t["infraspecific"] and t["url"]]
    return sp[0]["url"] if sp else None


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

    def after_in(section: str, label: str) -> str:
        """Line after `label`, searching only after the `section` heading."""
        try:
            start = lines.index(section)
        except ValueError:
            return ""
        for i in range(start + 1, len(lines) - 1):
            if lines[i] == label:
                return lines[i + 1]
        return ""

    facts["taxon"] = after("Scientific Name")
    facts["provinces"] = after("Provincial distribution")
    facts["endemism"] = after("Endemism")
    facts["range"] = after("Range")
    facts["habitat"] = after_in("Habitat and Ecology", "Description")
    facts["major_habitats"] = after("Major habitats")
    facts["synonyms"] = after("Synonyms")
    facts["common_names"] = after("Common Names")
    facts["family"] = after("Family")
    facts["assessment_date"] = after("Assessment Date")
    facts["population_trend"] = after("Population trend")
    return facts


def _combine_taxa(facts: dict, taxa: list[dict]) -> dict:
    """Decision W38: read the page of every listed subspecies or variety and
    combine them. A province of any of them is a province of the species."""
    pages = []
    for t in taxa:
        if t["url"] and " x " not in f" {_norm(t['label'])} ":
            page = fetch(t["url"])
            pages.append((t["label"], parse(page, t["url"])))
    if not pages:
        return facts
    def union(key, sep):
        out = []
        for _, p in pages:
            for v in (p.get(key) or "").split(sep):
                if v.strip() and v.strip() not in out:
                    out.append(v.strip())
        return (sep + " ").join(out)
    families = {p["family"] for _, p in pages if p.get("family")}
    return {**facts,
            "family": families.pop() if len(families) == 1 else "",
            "provinces": union("provinces", ","),
            "major_habitats": union("major_habitats", ","),
            "common_names": union("common_names", ","),
            "taxa_pages": [{"taxon": label, "url": p["url"], "provinces": p.get("provinces", "")}
                           for label, p in pages]}


def get(name: str, candidate_url: str | None,
        synonyms: list[str] | None = None, all_taxa: bool = False) -> dict | None:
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
        # Assessed only below species level: usable only if every listed
        # subspecies/variety has the same status.
        for n in names:
            taxa = genus_taxa(gpage, n)
            # Only one subspecies/variety listed: its page stands for the species
            # in South Africa (gives family, provinces and range).
            if len(taxa) == 1 and taxa[0]["url"]:
                page = fetch(taxa[0]["url"])
                if matches(page, n):
                    facts = parse(page, taxa[0]["url"])
                    facts["matched_name"] = n
                    return facts
            if taxa:
                statuses = sorted({t["status"] for t in taxa})
                facts = {"source": "redlist", "url": genus_url, "taxon": n,
                        "status": statuses[0] if len(statuses) == 1 else "",
                        "status_basis": "genus listing (infraspecific taxa)",
                        "infraspecific": [f"{t['label']}: {t['status']}" for t in taxa],
                        "provinces": "", "endemism": "", "range": "", "habitat": "",
                        "major_habitats": "", "synonyms": "", "common_names": "",
                        "assessment_date": "", "population_trend": "", "matched_name": n}
                return _combine_taxa(facts, taxa) if all_taxa else facts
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
    except FetchError as exc:
        if not exc.missing:
            raise
    return None


def search_candidate(name: str, synonyms: list[str] | None = None) -> str | None:
    """Find a starting page for get() through the site's own species search
    (search.php?sppsearch=..., first results page only). An exact species
    match gives its species page; otherwise any taxon of the same genus
    gives the genus listing, which get() then searches. None if not found."""
    from urllib.parse import quote_plus
    from .http import FetchError
    for cand in [name, *(synonyms or [])]:
        parts = cand.split()
        if len(parts) < 2:
            continue
        genus = parts[0]
        for query in (" ".join(parts[:2]), genus):
            try:
                page = fetch(BASE + "search.php?sppsearch=" + quote_plus(query))
            except FetchError as exc:
                if not exc.missing:
                    raise
                return None
            items = [(u, re.sub(r"<[^>]+>|\s+", " ", htmllib.unescape(t)).strip())
                     for u, t in re.findall(r"<a href='(species\.php\?species=[^']+)'[^>]*>(.*?)</a>", page, re.S)]
            exact = [u for u, t in items if re.match(re.escape(" ".join(parts[:2])) + r"\b", t)
                     and not INFRA.search(t) and not re.search(r" [x×] ", t)]
            if exact:
                return BASE + exact[0]
            same_genus = [u for u, t in items if t.startswith(genus + " ")]
            if same_genus:
                gid = re.search(r"species=(\d+)-", same_genus[0]).group(1)
                return BASE + f"genus.php?genus={gid}"
    # The search does not recognise some genera that are on the site (e.g.
    # Pappea), so fall back to its browse list of genera by first letter.
    for genus in dict.fromkeys(c.split()[0] for c in [name, *(synonyms or [])]):
        try:
            page = fetch(f"{BASE}genera.php?generalike={genus[0].lower()}")
        except FetchError as exc:
            if not exc.missing:
                raise
            continue
        for url, label in re.findall(r"<a href=['\"](genus\.php\?genus=\d+)['\"][^>]*>(.*?)</a>", page, re.S):
            if re.sub(r"<[^>]+>", "", label).strip() == genus:
                return BASE + url
    return None
