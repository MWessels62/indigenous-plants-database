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
    from .sources.http import FetchError

    batch = yaml.safe_load(Path(args.batch).read_text())
    wanted = set(args.sources.split(","))
    FACTS_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0

    def red_list(sp, name, syns):
        cand = sp.get("redlist") or redlist.search_candidate(name, syns)
        return redlist.get(name, cand, syns, all_taxa=bool(sp.get("subspecies_pages")))

    def pza_page(sp, name, syns):
        facts = pza.get(sp.get("pza_page") or name, syns)
        # filed under its subspecies name: the same plant, not a synonym
        if facts and str(facts["matched_name"]).startswith(name + " "):
            facts["matched_name"] = name
        return facts

    sources = [  # flag, facts key, label, text when absent, getter
        ("rh", "random_harvest", "RH", "not listed", lambda sp, n, s: random_harvest.get(n, s)),
        ("pza", "pza", "PZA", "no page", lambda sp, n, s: pza_page(sp, n, s)),
        ("wk", "witkoppen", "WK", "no post", lambda sp, n, s: witkoppen.get(n, s)),
        ("treesa", "treesa", "TreeSA", "no page", lambda sp, n, s: treesa.get(n, s)),
        ("redlist", "redlist", "RedList", "not found", red_list),
    ]
    for sp in batch["species"]:
        name, syns = sp["name"], sp.get("synonyms", [])
        path = FACTS_DIR / f"{slugify(name)}.json"
        facts = json.loads(path.read_text()) if path.exists() else {"name": name}
        errors = facts.pop("fetch_errors", {})
        status = []
        for flag, key, label, absent, getter in sources:
            if flag not in wanted:
                continue
            errors.pop(key, None)
            try:
                facts[key] = getter(sp, name, syns)
            except FetchError as exc:
                # A refusal or outage is not evidence that a page is absent.
                errors[key] = str(exc)
                status.append(f"{label} ERROR ({exc})")
                continue
            ok = (facts[key].get("status") or "?") if key == "redlist" and facts[key] else "ok"
            status.append(f"{label} " + (ok if facts[key] else absent))
        if errors:
            facts["fetch_errors"] = errors
            failed += 1
        path.write_text(json.dumps(facts, indent=1, ensure_ascii=False))
        print(f"{name:28s} " + " | ".join(status), flush=True)
    if failed:
        print(f"FETCH ERRORS for {failed} plant(s): re-run this command before building.")
    return 1 if failed else 0


def cmd_reparse(args) -> int:
    """Re-parse saved PlantZAfrica and Red List pages after a parser change (no network)."""
    from .sources import pza, redlist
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
        old = facts.get("redlist")
        if old and "species.php" in old["url"] and _cache_path(old["url"]).exists():
            new = redlist.parse(_cache_path(old["url"]).read_text(encoding="utf-8"), old["url"])
            facts["redlist"] = {**old, **new}
        path.write_text(json.dumps(facts, indent=1, ensure_ascii=False))
        print(f"{sp['name']:28s} zones: {len((facts.get('pza') or {}).get('zones', []))}")
    return 0


def cmd_build(args) -> int:
    from .records import build
    batch = yaml.safe_load(Path(args.batch).read_text())
    paths = [FACTS_DIR / f"{slugify(sp['name'])}.json" for sp in batch["species"]]
    bad = [p.stem for p in paths if p.exists() and json.loads(p.read_text()).get("fetch_errors")]
    if bad:
        print("Not building: these plants have fetch errors, re-run fetch first: " + ", ".join(bad))
        return 1
    for sp in batch["species"]:
        rec = build(sp)
        unk = [k for k, v in rec["values"].items() if v == "Unknown"]
        print(f"{rec['botanical_name']:28s} {rec['confidence']:6s} Unknown: {len(unk)}")
    return 0


def cmd_add(args) -> int:
    if cmd_fetch(args) or cmd_build(args):
        return 1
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
