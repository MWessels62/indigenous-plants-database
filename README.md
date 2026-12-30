# SA Indigenous Plants – Johannesburg 🌿

A filterable Google Sheet of South African indigenous plants that grow well in
Johannesburg (Highveld: ~1,750 m, summer rain, dry winters, regular hard frost),
built from cited sources with a record of the evidence behind every value.

**Rule number one: no invented data.** Every value is taken from a cited source
sentence or structured field. If no source supports a value, the cell says
`Unknown` and the row's confidence is lowered.

---

## How it works

```
sources  →  facts  →  mapping  →  records  →  checks  →  Sheet
(fetch)     (parse)   (values +   (YAML +     (quality   (upsert by
                       evidence)   overrides)  report)    botanical name)
```

| Step | Code | Output |
|---|---|---|
| Fetch source pages politely | `plantdb/sources/*.py` | cached pages in `.cache/http/` |
| Parse pages into facts | same modules | `data/source_facts/<plant>.json` (git-ignored) |
| Map facts to Sheet values + evidence | `plantdb/mapping.py` | |
| Build records, apply review overrides | `plantdb/records.py` | `data/plants/<plant>.yaml` |
| Quality checks | `plantdb/validate.py` | printed report |
| Plan the Sheet upsert | `plantdb/rows.py` | row updates/appends |
| Write to the Sheet | Claude Code's Google Sheets connector | Plants tab |

The schema (columns, dropdown values, definitions) lives in one place:
`plantdb/schema.py`. The Lookups and Data Dictionary tabs are generated from it.

Every judgement call the data depends on (scope, source order, how source wording
is read, conflicts, confidence) is logged in `plantdb/decisions.py`, which fills the
**Assumptions & Decisions** tab. Each entry gives the reason, the effect on the data,
who decided it (the owner, or Claude as a working assumption) and its status:
*Agreed*, *In use – not reviewed* or *Open question*. Filter the Status column to
see what still needs review. When a rule changes, update the entry and rewrite the tab.

### Sources (priority order)

1. **SANBI PlantZAfrica** (pza.sanbi.org): plant descriptions and growing notes.
2. **SANBI Red List** (redlist.sanbi.org): conservation status, distribution and habitat.
3. **Random Harvest Nursery** (randomharvest.co.za): growing attributes and Gauteng availability.
4. **Witkoppen Wildflower Nursery** (witkoppenwildflower.co.za): spread, thorns, roots and
   maintenance only. The site appears unmaintained (homepage spam, no updates since ~2022), so
   only plant posts are read and it is not used for availability.
5. **Tree SA** (treesa.org): thorns and roots for trees; cited only where it supplies a value.
6. **Botha & Penrith (2009)**, *J. S. Afr. Vet. Assoc.*: pet toxicity, by genus, through the
   hand-reviewed table `data/reference/botha_penrith_2009.yaml` (only reviewed genera are used).
7. **Small-garden tree articles** (Property24, Home-Dzine, Estate Living): a listed tree counts as
   low root risk when no source says otherwise (`data/reference/small_garden_trees.yaml`).

Fetch a batch from all sources with `python -m plantdb fetch <batch.yaml>`
(`--sources rh,pza,redlist,wk,treesa` to choose).

The full list, with access dates and status, is in the Sheet's **Sources** tab.

**Fetching is polite:**
- Each host's `robots.txt` is read before its first page request, and disallowed paths are never requested.
- There is at least 10 seconds between requests to the same site.
- Every page is cached, so re-runs don't re-fetch.
- If a site refuses requests, fetching from it stops for that run.
- A page counts as missing only when the site says so. Any refusal, outage or timeout is reported as an error, and that plant isn't built until a later fetch succeeds.

SANBI's firewall rejects non-browser clients, so a standard browser identifier is used
for the two SANBI sites (the project owner approved this).

### How values are decided

| Basis | Meaning | Effect on confidence |
|---|---|---|
| **stated** | The source says it directly ("fast-growing") | none |
| **mapped** | A source category translated to our scale (RH "Frost Hardy" → Hardy) | none |
| **derived** | Inferred from a specific cited sentence ("tolerates drought and neglect" → Low maintenance) | row capped at **Medium**; noted in Notes |

- **Conflicts:** the most conservative value wins (lower frost or drought tolerance, slower
  growth), and the conflict is written in Notes. For size, the widest range across sources is used.
- **A source that contradicts itself** on a field (e.g. Random Harvest tagging a plant both
  "Drought Hardy" and "Needs Watering") is set aside for that field, and the other sources
  decide. If no other source has a value, its most conservative value is used. Either way it
  is noted.
- **Calculated columns:** *Flowering months (count)* is worked out by the script from
  *Flowering months* (Unknown when the months are Unknown). It is never typed in by hand.
- **Which plants are included:** the Red List says it is native to Gauteng, or a source
  says it grows well on the Highveld or in Gauteng gardens, or PlantZAfrica lists it for
  horticultural Zone 4 (Highveld, frost in winter). A plant that meets none of these is
  still kept: its Notes start "Highveld suitability: NOT YET PROVEN" and list what is known
  (Red List distribution, PlantZAfrica zones, small-garden recommendations, nursery
  availability) - decision S08. Existing rows are never deleted by the script.
  If you know from experience that such a plant does well, create
  `data/overrides/<plant>.yaml` with `owner_keep: {reason: ...}`; its note then says so. Every plant without explicit Gauteng
  information (including Zone 4-only plants) gets a line saying whether Random Harvest,
  a Gauteng nursery, sells it. If PlantZAfrica uses a different name for a plant, that
  name is added as a synonym.
- **Pet toxicity** is Toxic or Mildly toxic only when a source mentions dogs or pets, or the plant's
  genus is named in Botha & Penrith (2009). "Poisonous – dogs not confirmed" means a source gives a
  poison warning without mentioning dogs; the warning is quoted in Notes. Unknown doesn't mean safe.
- **Confidence:**
  - **Low:** only one source, or two or more key fields (frost, sun, water, drought, height, type) Unknown.
  - **Medium:** any value is derived, or the sources conflict.
  - **High:** everything else.

---

## Setup

You need Python 3.10+ and Claude Code with the **Google Sheets** and **Google Drive**
connectors enabled (claude.ai → Settings → Connectors). No Google Cloud project or service
account is needed.

```bash
git clone <this repo> && cd indigenous-plants-database
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file (it is git-ignored) with the Sheet's ID. The ID is the long part of the
Sheet's URL, between `/d/` and `/edit`:

```
SPREADSHEET_ID=your-sheet-id-here
```

The Sheet is called **"SA Indigenous Plants – Johannesburg"** in your Google Drive.

---

## Adding or updating plants

1. **List the plants** in a batch file, e.g. `data/batches/batch-02.yaml`:

   ```yaml
   batch: batch-02
   species:
     - {name: Searsia pyroides, synonyms: [Rhus pyroides]}
     - {name: Gazania krebsiana, synonyms: []}
   ```

   - `name` is the accepted botanical name.
   - `synonyms` are older names that sources may still use.
   - An optional `redlist:` URL points at the plant's Red List page.

2. **Run the single command** (fetch, build and quality checks in one go):

   ```bash
   python -m plantdb add data/batches/batch-02.yaml
   ```

3. **Ask Claude Code to sync the Sheet**, e.g. *"Sync data/plants to the Plants tab and log
   batch-02 in the Changelog."* Claude will:
   - read the Plants tab;
   - run `python -m plantdb rows <export.json>` to plan the upsert;
   - write the rows;
   - add a Changelog entry.

   Rows are matched on **Botanical name** (and synonyms), so re-running updates rows in place
   and never creates duplicates. Existing IDs are kept.

### Correcting a value (review overrides)

If a rule picks the wrong value, don't edit the Sheet by hand; it would be overwritten on
the next sync. Add `data/overrides/<plant-slug>.yaml` instead. Every override must cite its
source:

```yaml
frost:
  value: Moderate
  src: https://pza.sanbi.org/aloe-arborescens
  quote: "can tolerate moderate frost but is sensitive to severe frost"
  basis: stated            # or derived
  note: Reviewed 2026-12-20.
notes:
  - Grows well in Joburg with winter protection when young.
extra_sources:
  - https://example.org/page-used-for-the-override
```

Then run `python -m plantdb build <batch.yaml>` and sync again.

---

## Re-running the quality checks

```bash
python -m plantdb check
```

The checks report:
- duplicate botanical names (including synonyms) and duplicate IDs;
- every dropdown value matched against the Lookups lists;
- numbers are numbers, and min ≤ max;
- every row has at least one source URL;
- rows with any `Unknown` (with counts per column), Low-confidence rows and the confidence spread;
- a **spot-check of 5 random rows**: each evidence quote is re-found in the cached source page;
- how each plant meets the inclusion rule (Gauteng native, sentence, Zone 4 or owner exception);
- the Assumptions & Decisions log has unique IDs and only allowed Decided by / Status values.

The command exits with status 1 if any error is found.

---

## Commands

| Command | What it does |
|---|---|
| `python -m plantdb add <batch.yaml>` | fetch + build + check |
| `python -m plantdb fetch <batch.yaml> [--sources rh,pza,redlist]` | fetch and parse source pages |
| `python -m plantdb build <batch.yaml>` | build plant records from facts and overrides |
| `python -m plantdb reparse <batch.yaml>` | re-read saved PlantZAfrica pages after a parser change (no network) |
| `python -m plantdb check` | quality checks |
| `python -m plantdb rows <export.json>` | plan the Plants-tab upsert |
| `python -m plantdb decisions [--layout]` | values for the Assumptions & Decisions tab (`--layout`: the one-off requests that create it) |

## Files

```
plantdb/            the code (schema, sources, mapping, records, checks, sheet layout)
data/batches/       which plants to process, one file per batch
data/plants/        one YAML record per plant: values + evidence + notes
data/overrides/     manual, cited corrections
data/source_index/  Random Harvest plant index (name → page id)
.cache/, data/source_facts/   downloaded pages and parsed facts (git-ignored)
```

*Pet toxicity is a screening aid, not veterinary advice. No toxicity record doesn't mean a plant is safe.*
