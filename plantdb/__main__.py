"""Command line: python -m plantdb <command> ...

  fetch <batch.yaml> [--sources rh,pza,redlist]
        Fetch and parse source pages for every species in a batch file.
        Saves structured facts to data/source_facts/<slug>.json (git-ignored).
  add <batch.yaml> [--sources ...]
        One step for new plants: fetch + build + check.
  build <batch.yaml>
        Build data/plants/<slug>.yaml records (values + evidence) from the
        fetched facts and any data/overrides/<slug>.yaml review overrides.
  check
        Run the quality checks over data/plants/*.yaml and print a report.
  rows <sheet_export.json>
        Build the Plants-tab upsert plan (updates + appends) from the
        validated records and the current Sheet contents.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
FACTS_DIR = ROOT / "data" / "source_facts"


def slugify(name: str) -> str:
    return "-".join(name.lower().replace(".", "").split())


def cmd_fetch(args) -> int:
    from .sources import pza, random_harvest, redlist, treesa, witkoppen

    batch = yaml.safe_load(Path(args.batch).read_text())
    wanted = set(args.sources.split(","))
    FACTS_DIR.mkdir(parents=True, exist_ok=True)
    for sp in batch["species"]:
        name, syns = sp["name"], sp.get("synonyms", [])
        path = FACTS_DIR / f"{slugify(name)}.json"
        facts = json.loads(path.read_text()) if path.exists() else {"name": name}
        status = []
        if "rh" in wanted:
            facts["random_harvest"] = random_harvest.get(name, syns)
            status.append("RH " + ("ok" if facts["random_harvest"] else "not listed"))
        if "pza" in wanted:
            facts["pza"] = pza.get(name, syns)
            status.append("PZA " + ("ok" if facts["pza"] else "no page"))
        if "wk" in wanted:
            facts["witkoppen"] = witkoppen.get(name, syns)
            status.append("WK " + ("ok" if facts["witkoppen"] else "no post"))
        if "treesa" in wanted:
            facts["treesa"] = treesa.get(name, syns)
            status.append("TreeSA " + ("ok" if facts["treesa"] else "no page"))
        if "redlist" in wanted:
            cand = sp.get("redlist") or redlist.search_candidate(name, syns)
            facts["redlist"] = redlist.get(name, cand, syns)
            status.append("RedList " + (facts["redlist"]["status"] or "?")
                          if facts["redlist"] else "RedList not found")
        path.write_text(json.dumps(facts, indent=1, ensure_ascii=False))
        print(f"{name:28s} " + " | ".join(status), flush=True)
    return 0


def cmd_reparse(args) -> int:
    """Re-parse saved PlantZAfrica pages after a parser change (no network)."""
    from .sources import pza
    from .sources.http import _cache_path
    batch = yaml.safe_load(Path(args.batch).read_text())
    for sp in batch["species"]:
        path = FACTS_DIR / f"{slugify(sp['name'])}.json"
        facts = json.loads(path.read_text())
        old = facts.get("pza")
        if old and _cache_path(old["url"]).exists():
            new = pza.parse(_cache_path(old["url"]).read_text(encoding="utf-8"), old["url"])
            new["matched_name"] = old.get("matched_name")
            facts["pza"] = new
            path.write_text(json.dumps(facts, indent=1, ensure_ascii=False))
        print(f"{sp['name']:28s} zones: {len((facts.get('pza') or {}).get('zones', []))}")
    return 0


def cmd_build(args) -> int:
    from .records import build
    batch = yaml.safe_load(Path(args.batch).read_text())
    for sp in batch["species"]:
        rec = build(sp)
        unk = [k for k, v in rec["values"].items() if v == "Unknown"]
        print(f"{rec['botanical_name']:28s} {rec['confidence']:6s} Unknown: {len(unk)}")
    return 0


def cmd_add(args) -> int:
    cmd_fetch(args)
    cmd_build(args)
    return cmd_check(args)


def cmd_check(args) -> int:
    from .validate import run_checks
    report = run_checks()
    print(report.text())
    return 1 if report.errors else 0


def cmd_rows(args) -> int:
    from .rows import upsert_plan
    plan = upsert_plan(json.loads(Path(args.export).read_text()))
    print(json.dumps(plan, ensure_ascii=False))
    return 0


def cmd_decisions(args) -> int:
    """Print the Assumptions & Decisions tab: values, or the one-off layout."""
    from . import decisions, sheet
    errs = decisions.check()
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 1
    out = sheet.decisions_tab_requests() if args.layout else sheet.decisions_values()
    print(json.dumps(out, ensure_ascii=False))
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m plantdb")
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("batch")
    f.add_argument("--sources", default="rh,pza,redlist,wk,treesa")
    f.set_defaults(func=cmd_fetch)
    a = sub.add_parser("add")
    a.add_argument("batch")
    a.add_argument("--sources", default="rh,pza,redlist,wk,treesa")
    a.set_defaults(func=cmd_add)
    b = sub.add_parser("build")
    b.add_argument("batch")
    b.set_defaults(func=cmd_build)
    rp = sub.add_parser("reparse")
    rp.add_argument("batch")
    rp.set_defaults(func=cmd_reparse)
    c = sub.add_parser("check")
    c.set_defaults(func=cmd_check)
    d = sub.add_parser("decisions")
    d.add_argument("--layout", action="store_true",
                   help="print the batchUpdate requests that create the tab")
    d.set_defaults(func=cmd_decisions)
    r = sub.add_parser("rows")
    r.add_argument("export")
    r.set_defaults(func=cmd_rows)
    args = p.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
