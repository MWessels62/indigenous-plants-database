"""Plant records: data/plants/<slug>.yaml, one per species.

A record = the Sheet values + the evidence behind each value. Records are
rebuilt from source facts (data/source_facts/) and manual review overrides
(data/overrides/<slug>.yaml). IDs, once assigned, are kept.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import yaml

from . import schema
from .mapping import build_record

ROOT = Path(__file__).resolve().parents[1]
PLANTS_DIR = ROOT / "data" / "plants"
OVERRIDES_DIR = ROOT / "data" / "overrides"
FACTS_DIR = ROOT / "data" / "source_facts"


def slugify(name: str) -> str:
    return "-".join(name.lower().replace(".", "").split())


def load_all() -> list[dict]:
    return [yaml.safe_load(p.read_text()) for p in sorted(PLANTS_DIR.glob("*.yaml"))]


def _apply_overrides(rec: dict, slug: str) -> None:
    """Overrides: {field: {value: ..., src: rh|pza|redlist|<url>, quote: ...,
    basis: stated|derived, note: ...}}. Each must cite its source."""
    path = OVERRIDES_DIR / f"{slug}.yaml"
    if not path.exists():
        return
    for key, ov in (yaml.safe_load(path.read_text()) or {}).items():
        if key == "notes":
            rec["notes"] += list(ov)
            continue
        if key == "extra_sources":
            rec["source_urls"] += [u for u in ov if u not in rec["source_urls"]]
            continue
        if not isinstance(ov, dict) or "value" not in ov or not ov.get("quote"):
            raise ValueError(f"{path}: override for {key} needs value and quote")
        rec["values"][key] = ov["value"]
        rec["evidence"][key] = [{"src": ov.get("src", "?"),
                                 "basis": ov.get("basis", "stated"),
                                 "quote": ov["quote"]}]
        if ov.get("basis") == "derived" and key not in rec["derived_fields"]:
            rec["derived_fields"].append(key)
        if ov.get("note"):
            rec["notes"].append(ov["note"])
    rec["overridden"] = True


def _confidence(rec: dict) -> str:
    from .mapping import KEY_FIELDS
    unknown_key = [k for k in KEY_FIELDS if rec["values"].get(k) == schema.UNKNOWN]
    if len(unknown_key) >= 2 or len(rec["source_urls"]) <= 1:
        return "Low"
    if rec["derived_fields"] or any("sources differ" in n or "contradicts itself" in n
                                    for n in rec["notes"]):
        return "Medium"
    return "High"


def build(batch_entry: dict, today: str | None = None) -> dict:
    name = batch_entry["name"]
    slug = slugify(name)
    facts = json.loads((FACTS_DIR / f"{slug}.json").read_text())
    rec = build_record(facts, batch_entry)
    _apply_overrides(rec, slug)
    rec["confidence"] = _confidence(rec)
    path = PLANTS_DIR / f"{slug}.yaml"
    old = yaml.safe_load(path.read_text()) if path.exists() else {}
    rec["id"] = old.get("id", "")
    rec["last_updated"] = old.get("last_updated", "")
    comparable = ("values", "notes", "source_urls", "confidence")
    if any(old.get(k) != rec.get(k) for k in comparable):
        rec["last_updated"] = today or dt.date.today().isoformat()
    ordered = {k: rec[k] for k in ("id", "botanical_name", "confidence",
                                   "last_updated", "source_urls", "notes",
                                   "derived_fields", "values", "evidence")}
    PLANTS_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(ordered, sort_keys=False, allow_unicode=True,
                                   width=100))
    return ordered


def sheet_row(rec: dict) -> list:
    """Record -> list of cell values in Plants column order."""
    vals = dict(rec["values"])
    vals["id"] = rec["id"]
    vals["notes"] = " ".join(rec["notes"])
    vals["source_urls"] = "\n".join(rec["source_urls"])
    vals["confidence"] = rec["confidence"]
    vals["last_updated"] = rec["last_updated"]
    row = []
    for c in schema.COLUMNS:
        v = vals.get(c.key, "")
        if v is None:
            v = ""
        row.append(v)
    from .sheet import safe_cell
    return [safe_cell(c) for c in row]
