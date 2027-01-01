"""Quality checks, run after every batch (python -m plantdb check).

1. No duplicate botanical names (names and synonyms cross-checked)
2. Every controlled-vocabulary value matches the Lookups
3. Numeric fields are numbers (or Unknown), with min <= max
4. Every row has at least one Source URL
5. Report: rows, rows with any Unknown, rows rated Low confidence
6. Spot-check 5 random rows: every evidence quote must appear in the
   cached source page it cites.
"""

from __future__ import annotations

import html as htmllib
import random
import re
from dataclasses import dataclass, field

from . import schema
from .mapping import FROST_TENDER_FLAG
from .records import FACTS_DIR, load_all
from .sources.http import _cache_path


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    lines: list[str] = field(default_factory=list)

    def text(self) -> str:
        out = list(self.lines)
        out.append("")
        out.append(f"ERRORS: {len(self.errors)}")
        out += [f"  - {e}" for e in self.errors]
        return "\n".join(out)


def _norm(s: str) -> str:
    s = htmllib.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def _structured_check(key: str, quote: str, value, url: str, page_raw: str) -> bool | None:
    """Evidence that is a parsed structure rather than a sentence: verify by
    re-parsing the cached page. None = not a structured quote."""
    page = _norm(page_raw)
    if quote.startswith("Common Names block:"):
        names = re.split(r"[;,]", quote.split(":", 1)[1])
        return all(_norm(n.strip()) in page for n in names if n.strip())
    if quote.startswith("Flowering calendar:"):
        from .sources import random_harvest
        months = [m.strip() for m in quote.split(":", 1)[1].split(",")]
        cal = random_harvest.parse_detail(page_raw, url)["calendar"].get("flowering", [])
        return cal == months
    if quote.startswith("Genus listing:"):
        from .sources import redlist
        for item in quote.split(":", 1)[1].split(";"):
            label, _, status = item.rpartition(":")
            label, status = label.strip(), status.strip()
            taxa = redlist.genus_taxa(page_raw, " ".join(label.split()[:2]))
            if not any(t["label"] == label and t["status"] == status for t in taxa):
                return False
        return True
    if quote.startswith("Horticultural zones:"):
        from .sources import pza
        return quote.split(":", 1)[1].strip() in pza.parse(page_raw, url)["zones"]
    if quote.startswith("Status and Criteria: Data Deficient ("):
        # the page spells the category out; the Sheet uses the short form
        from .sources import redlist
        value = quote.split(":", 1)[1].strip()
        full = [k for k, v in redlist.SHEET_VALUE.items() if v == value]
        # the full wording must sit in the status field, not in the text below
        m = re.search(r"status and criteria (.{0,80})", page)
        return bool(m) and any(m.group(1).startswith(_norm(f)) for f in full)
    if quote.startswith("Listed in Random Harvest catalogue:"):
        return True  # the cited page itself is the evidence; it was fetched OK
    return None


def _pdf_text(path) -> str:
    from pypdf import PdfReader
    return " ".join((pg.extract_text() or "") for pg in PdfReader(str(path)).pages)


def _quote_in_source(quote: str, url: str, key: str = "", value=None) -> bool | None:
    path = _cache_path(url)
    if not path.exists():
        pdf = path.with_suffix(".bin")
        if not pdf.exists():
            return None
        # PDF sources (e.g. Botha & Penrith 2009): hyphenation and columns
        # differ, so compare letters only.
        squash = lambda x: re.sub(r"[^a-z]", "", x.lower())
        return squash(quote)[:120] in squash(_pdf_text(pdf))
    raw = path.read_text(encoding="utf-8")
    st = _structured_check(key, quote, value, url, raw)
    if st is not None:
        return st
    page = _norm(raw)
    q = quote.rstrip("…")
    q = q.removeprefix("Drought tolerance High: ")   # derived from the label after it
    # Structured quotes are "Label: value"; check the value part.
    if ":" in q and len(q.split(":", 1)[0]) < 40:
        q = q.split(":", 1)[1]
    parts = [p for p in _norm(q).split(" ") if p]
    if not parts:
        return None
    probe = " ".join(parts[: min(len(parts), 12)])
    return probe in page


def _in_subspecies_pages(quote: str, urls: list[str], key: str) -> bool:
    """Decision W38: values combined from several Red List pages. Every listed
    item (name, province, habitat) must be on one of the cited pages; a
    subspecies' own province list must be on one page as a whole."""
    pages = [u for u in urls if "redlist.sanbi.org/species.php" in u]
    if len(pages) < 2 and not (pages and any("redlist.sanbi.org/genus.php" in u for u in urls)):
        return False
    if any(_quote_in_source(quote, u, key) for u in pages):
        return True
    label = next((x for x in ("Provincial distribution:", "Major habitats:", "Common Names") if quote.startswith(x)), None)
    if not label:
        return False
    texts = [_norm(_cache_path(u).read_text(encoding="utf-8")) for u in pages]
    items = [_norm(x.rstrip("…")) for x in quote[len(label):].split(",") if x.strip()]
    return bool(items) and all(any(i in t for t in texts) for i in items)


EXOTIC = re.compile(r"\b(?:is|are) (?:an? )?(?:naturali[sz]ed exotic|introduced weed|alien (?:plant|weed)|"
                    r"exotic (?:plant|weed|species))", re.I)


def _exotic_wording(name: str) -> str:
    """Wording in the saved source facts that calls this plant non-native, if any."""
    path = FACTS_DIR / ("-".join(name.lower().replace(".", "").split()) + ".json")
    m = EXOTIC.search(path.read_text()) if path.exists() else None
    return m.group(0) if m else ""


def run_checks(spot_n: int = 5, seed: int | None = None) -> Report:
    r = Report()
    recs = load_all()
    lookups = {k: set(v) for k, v in schema.LOOKUPS.items()}
    from . import decisions
    r.errors += [f"Assumptions & Decisions: {e}" for e in decisions.check()]

    # 1. Duplicates
    seen: dict[str, str] = {}
    for rec in recs:
        names = [rec["botanical_name"]] + [
            s.strip() for s in (rec["values"].get("synonyms") or "").split(";") if s.strip()]
        for n in names:
            k = n.lower()
            if k in seen and seen[k] != rec["botanical_name"]:
                r.errors.append(f"Duplicate name '{n}' in {rec['botanical_name']} and {seen[k]}")
            seen.setdefault(k, rec["botanical_name"])
    ids = [rec.get("id") for rec in recs if rec.get("id")]
    if len(ids) != len(set(ids)):
        r.errors.append("Duplicate IDs found")

    unknown_rows, low_rows = [], []
    for rec in recs:
        name, vals = rec["botanical_name"], rec["values"]
        # 2. Controlled vocab
        for c in schema.COLUMNS:
            if not c.lookup:
                continue
            v = rec["confidence"] if c.key == "confidence" else vals.get(c.key, "")
            if v in ("", None):
                if c.required:
                    r.errors.append(f"{name}: {c.header} is empty")
                continue
            items = v.split(schema.MULTI_SEP) if c.kind == "multi" else [v]
            for it in items:
                if it not in lookups[c.lookup]:
                    r.errors.append(f"{name}: {c.header} value '{it}' not in Lookups")
            if c.kind == "multi" and len(items) > 1 and schema.UNKNOWN in items:
                r.errors.append(f"{name}: {c.header} mixes Unknown with values")
        # 3. Numbers
        gh, hm = vals.get("garden_height_max"), vals.get("height_max")
        if not (isinstance(gh, (int, float)) or gh == schema.UNKNOWN):
            r.errors.append(f"{name}: garden_height_max is not a number or Unknown ({gh!r})")
        if isinstance(gh, (int, float)) and isinstance(hm, (int, float)) and gh > hm:
            r.errors.append(f"{name}: Garden height max {gh} m is above Height max {hm} m")
        for lo, hi in schema.NUMERIC_PAIRS:
            a, b = vals.get(lo), vals.get(hi)
            for k, x in ((lo, a), (hi, b)):
                if not (isinstance(x, (int, float)) or x == schema.UNKNOWN):
                    r.errors.append(f"{name}: {k} is not a number or Unknown ({x!r})")
            if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a > b:
                r.errors.append(f"{name}: {lo} {a} > {hi} {b}")
        # 3b. Calculated count must match the months listed
        fm, fc = vals.get("flowering_months"), vals.get("flowering_count")
        want = schema.UNKNOWN if fm in (schema.UNKNOWN, None, "") else len(fm.split(schema.MULTI_SEP))
        if fc != want:
            r.errors.append(f"{name}: Flowering months (count) is {fc!r}, expected {want!r}")
        # 3c. Decision S03: Tender plants, and only those, carry the flag
        flagged = FROST_TENDER_FLAG in rec["notes"]
        if flagged != (vals.get("frost") == "Tender"):
            r.errors.append(f"{name}: Frost is {vals.get('frost')} but the frost-tender flag is "
                            + ("present" if flagged else "missing"))
        # 3d. Decision W23: a source that calls the plant an exotic needs an answer in Notes
        exotic = _exotic_wording(name)
        if exotic and not any(n.startswith("Origin:") for n in rec["notes"]):
            r.errors.append(f"{name}: a source says it is not native ({exotic}); leave it out (W23) "
                            "or explain under 'Origin:' in Notes")
        # 4. Sources
        if not rec.get("source_urls"):
            r.errors.append(f"{name}: no Source URL")
        if any(v == schema.UNKNOWN for v in vals.values()):
            unknown_rows.append(name)
        if rec["confidence"] == "Low":
            low_rows.append(name)

    # 5. Report
    r.lines.append(f"Rows checked: {len(recs)}")
    r.lines.append(f"Rows with any 'Unknown': {len(unknown_rows)}")
    counts = {}
    for rec in recs:
        for k, v in rec["values"].items():
            if v == schema.UNKNOWN:
                counts[k] = counts.get(k, 0) + 1
    if counts:
        r.lines.append("  Unknown by column: " + ", ".join(
            f"{schema.COLUMN_BY_KEY[k].header} {n}" for k, n in
            sorted(counts.items(), key=lambda kv: -kv[1])))
    r.lines.append(f"Rows rated Low confidence: {len(low_rows)}" +
                   (f" ({', '.join(low_rows)})" if low_rows else ""))
    conf = {}
    for rec in recs:
        conf[rec["confidence"]] = conf.get(rec["confidence"], 0) + 1
    r.lines.append("Confidence: " + ", ".join(f"{k} {v}" for k, v in sorted(conf.items())))

    # Inclusion rule (decisions S05–S07)
    basis = {}
    for rec in recs:
        inc = rec.get("inclusion")
        if not inc:
            r.errors.append(f"{rec['botanical_name']}: no inclusion result (rebuild the record)")
            continue
        basis.setdefault(inc["basis"], []).append(rec["botanical_name"])
    labels = {"native": "Gauteng native (Red List)", "sentence": "source sentence",
              "zone4": "PlantZAfrica Zone 4", "owner": "owner exception",
              "unproven": "not yet proven (kept, S08)", "none": "FAIL – not added"}
    r.lines.append("Inclusion rule: " + ", ".join(
        f"{labels[k]} {len(v)}" for k, v in basis.items()))
    for k in ("owner", "unproven", "none"):
        if basis.get(k):
            r.lines.append(f"  {labels[k]}: {', '.join(basis[k])}")

    # 6. Spot-check
    rng = random.Random(seed)
    sample = rng.sample(recs, min(spot_n, len(recs)))
    r.lines.append("")
    r.lines.append(f"Spot-check of {len(sample)} random rows (evidence quote found in cited source page):")
    src_url = {}
    for rec in sample:
        urls = rec.get("source_urls", [])
        src_url = {"rh": next((u for u in urls if "randomharvest" in u), None),
                   "pza": next((u for u in urls if "pza.sanbi" in u), None),
                   "redlist": next((u for u in urls if "redlist.sanbi" in u), None),
                   "wk": next((u for u in urls if "witkoppenwildflower" in u), None),
                   "botha2009": next((u for u in urls if "jsava" in u), None),
                   "treesa": next((u for u in urls if "treesa.org" in u), None)}
        ok = bad = skipped = 0
        failures = []
        ev_items = list(rec.get("evidence", {}).items())
        ev_items.append(("inclusion", rec.get("inclusion", {}).get("evidence", [])))
        for key, evs in ev_items:
            if rec["values"].get(key) == schema.UNKNOWN:
                continue
            for ev in evs:
                url = src_url.get(ev["src"]) or (ev["src"] if ev["src"].startswith("http") else None)
                if not url or ev["src"] == "batch":
                    skipped += 1
                    continue
                found = _quote_in_source(ev["quote"], url, key, rec["values"].get(key))
                if not found and ev["src"] == "redlist":
                    found = _in_subspecies_pages(ev["quote"], urls, key) or found
                if found is None:
                    skipped += 1
                elif found:
                    ok += 1
                else:
                    bad += 1
                    failures.append(f"{key}: “{ev['quote'][:70]}”")
        status = "PASS" if bad == 0 else "CHECK"
        r.lines.append(f"  {status} {rec['botanical_name']}: {ok} quotes verified, "
                       f"{bad} not found, {skipped} not checkable")
        for f in failures[:5]:
            r.lines.append(f"      not found → {f}")
    return r
