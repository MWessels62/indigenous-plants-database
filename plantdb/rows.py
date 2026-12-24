"""Plan an idempotent upsert of records into the Plants tab.

Input: the current Plants tab values (header + rows), as returned by the
Sheets connector's get_values for Plants!A1:<last column> (AR with 44 columns).
Output: {"updates": [{"range": "Plants!A5:AQ5", "values": [[...]]}, ...],
         "assigned_ids": {...}, "summary": {...}}
Rows are matched on Botanical name (case-insensitive, synonyms too), so
re-running updates rows in place and never duplicates them.
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

from . import schema
from .records import PLANTS_DIR, load_all, sheet_row, slugify
from .sheet import col_letter

LAST_COL = col_letter(len(schema.COLUMNS) - 1)


def _norm_cell(v):
    """Comparable form of a cell: numbers by value, so the Sheet's formatted
    "2.0" equals the record's 2 and a re-run changes nothing."""
    s = str(v).strip()
    try:
        return repr(round(float(s), 6))
    except ValueError:
        return s


def upsert_plan(sheet_values: list[list]) -> dict:
    header, rows = (sheet_values[0] if sheet_values else []), sheet_values[1:]
    if header and header != schema.HEADERS:
        raise ValueError("Plants header does not match the schema; re-run sheet setup first.")
    name_col = schema.HEADERS.index("Botanical name")
    syn_col = schema.HEADERS.index("Synonyms")
    by_name: dict[str, int] = {}
    max_id = 0
    last_used = 1  # 1-based sheet row of the header
    for i, row in enumerate(rows, start=2):
        if not any(str(c).strip() for c in row):
            continue
        last_used = i
        if len(row) > name_col and row[name_col]:
            by_name[row[name_col].strip().lower()] = i
        if len(row) > syn_col and row[syn_col]:
            for s in str(row[syn_col]).split(";"):
                if s.strip():
                    by_name.setdefault(s.strip().lower(), i)
        m = re.match(r"P(\d+)$", str(row[0]).strip()) if row else None
        if m:
            max_id = max(max_id, int(m.group(1)))
    for rec in load_all():
        m = re.match(r"P(\d+)$", rec.get("id") or "")
        if m:
            max_id = max(max_id, int(m.group(1)))

    updates, assigned, added, changed, unchanged = [], {}, [], [], []
    excluded, fails_in_sheet = [], []
    next_row = last_used + 1
    for rec in load_all():
        qualifies = rec.get("inclusion", {}).get("qualifies", True)
        keys = [rec["botanical_name"].lower()] + [
            s.strip().lower() for s in (rec["values"].get("synonyms") or "").split(";") if s.strip()]
        row_no = next((by_name[k] for k in keys if k in by_name), None)
        if not qualifies:
            # Fails the inclusion rule: never added; an existing row is left
            # untouched for the owner to decide (rows are not deleted by script).
            (fails_in_sheet if row_no is not None else excluded).append(rec["botanical_name"])
            continue
        if row_no is not None:
            existing_id = str(rows[row_no - 2][0]).strip()
            if existing_id and rec.get("id") != existing_id:
                rec["id"] = existing_id
                assigned[rec["botanical_name"]] = existing_id
        if not rec.get("id"):
            max_id += 1
            rec["id"] = f"P{max_id:04d}"
            assigned[rec["botanical_name"]] = rec["id"]
        if rec["botanical_name"] in assigned:
            path = PLANTS_DIR / f"{slugify(rec['botanical_name'])}.yaml"
            stored = yaml.safe_load(path.read_text())
            stored["id"] = rec["id"]
            path.write_text(yaml.safe_dump(stored, sort_keys=False, allow_unicode=True, width=100))
        new_row = sheet_row(rec)
        if row_no is None:
            row_no = next_row
            next_row += 1
            added.append(rec["botanical_name"])
        else:
            current = rows[row_no - 2] + [""] * (len(new_row) - len(rows[row_no - 2]))
            # Sheets hides one leading apostrophe (the text marker safe_cell adds).
            shown = [b[1:] if isinstance(b, str) and b.startswith("'") else b for b in new_row]
            if [_norm_cell(a) for a in current] == [_norm_cell(b) for b in shown]:
                unchanged.append(rec["botanical_name"])
                continue
            changed.append(rec["botanical_name"])
        updates.append({"range": f"Plants!A{row_no}:{LAST_COL}{row_no}", "values": [new_row]})
    return {"updates": updates, "assigned_ids": assigned,
            "summary": {"added": added, "updated": changed, "unchanged": unchanged,
                        "excluded": excluded, "fails_rule_but_in_sheet": fails_in_sheet}}
