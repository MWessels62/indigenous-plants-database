"""Turn parsed source facts into Sheet values, with evidence for each.

Every value carries Evidence: which source, the exact words it came from,
and whether it was
  - "stated":  the source says it outright,
  - "mapped":  a documented 1:1 vocabulary mapping (e.g. RH 'Frost Hardy'
               -> Hardy; see the Data Dictionary), or
  - "derived": worked out from a specific source sentence (Option B).
Nothing comes from general knowledge. No evidence -> "Unknown".

Conflicts between sources are resolved conservatively and noted.
Manual review overrides live in data/overrides/<slug>.yaml and always win
(each override must carry its own source quote).
"""

from __future__ import annotations

import calendar
import re
from pathlib import Path
from dataclasses import dataclass, field

from . import schema

U = schema.UNKNOWN


@dataclass
class Evidence:
    src: str            # rh | pza | redlist | batch
    basis: str          # stated | mapped | derived
    quote: str


@dataclass
class Field:
    value: object = U
    evidence: list[Evidence] = field(default_factory=list)
    note: str = ""


CITATION = re.compile(r"\b(?:19|20)\d\d\b.*(?:\d+\(\d+\)|Publications?|Press|Briza|Struik|"
                      r"Plantsman|Journal|Bothalia|Strelitzia|\bet al\b|\beds?\.)", re.I)
PROPAGATION = re.compile(r"\b(?:sow|sown|sowing|seeds?|seedlings?|cuttings?|germinat\w*|"
                         r"propagat\w*|transplant\w*|black bags?|seed ?trays?|potting|rooting|"
                         r"hormone|offsets?)\b|thin layer of (?:sand|soil|compost|potting)", re.I)
PARASITE = re.compile(r"mistletoe|parasit|\bViscum\b", re.I)
PARTS = re.compile(r"\b(?:flowers?|florets?|spikes?|lea(?:f|ves)|leaflets?|fruits?|seeds?|pods?|"
                   r"bulbs?|corms?|tubers?|petals?|berr(?:y|ies)|capsules?|inflorescences?|"
                   r"racemes?|stems?|stalks?|thorns?|spines?|roots?|bracts?|cones?|"
                   r"trunks?|flower ?heads?|capitul(?:a|um)|corollas?|lobes?|calyx|calyces|anthers?|stamens?|sepals?|tepals?)\b", re.I)


# "T. floribunda", "approx. 7 m", "var. angustifolia": not a sentence end when
# a lower-case word, number or ± follows.
ABBREV = re.compile(r"(?:\b[A-Z]|\b(?:approx|ca|c|var|subsp|ssp|spp?|cf|diam|pers|e\.g|i\.e))\.$")


def _sentences(*texts: str) -> list[str]:
    out = []
    for t in texts:
        if not t:
            continue
        sents: list[str] = []
        for part in re.split(r"(?<=[.!?])\s+", t):
            if sents and ABBREV.search(sents[-1]) and re.match(r"[a-z0-9±]", part):
                sents[-1] += " " + part
            else:
                sents.append(part)
        out += [x.strip() for x in sents if x.strip() and not CITATION.search(x)]
    return out


def _find(pattern: str, sentences: list[str]) -> str | None:
    rx = re.compile(pattern, re.I)
    for s in sentences:
        if rx.search(s):
            return s
    return None


def _short(s: str, n: int = 160) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


PROVINCE_NAMES = {
    "gauteng": "Gauteng", "limpopo": "Limpopo", "mpumalanga": "Mpumalanga",
    "north west": "North West", "north west province": "North West",
    "northwest": "North West", "free state": "Free State",
    "kwazulu natal": "KwaZulu-Natal", "kwazulu-natal": "KwaZulu-Natal",
    "kzn": "KwaZulu-Natal", "natal": "KwaZulu-Natal", "eastern cape": "Eastern Cape",
    "western cape": "Western Cape", "northern cape": "Northern Cape",
}
POISON_NO_DOGS = "Poisonous – dogs not confirmed"       # decision W37
FROST_RANK = {"Tender": 0, "Moderate": 1, "Hardy": 2}
LEVEL_RANK = {"Low": 0, "Medium": 1, "High": 2}
GROWTH_RANK = {"Slow": 0, "Medium": 1, "Fast": 2}

RH_FROST = {"Frost Hardy": "Hardy", "Very hardy": "Hardy",
            "Fairly Hardy": "Moderate", "Protect when young": "Moderate",
            "Susceptible to Frost": "Tender", "Delicate": "Tender"}
RH_DROUGHT = {"Drought Resistant": "High", "Drought Hardy": "Medium",
              "Needs Watering": "Low"}
RH_GROWTH = {"Fast Growing": "Fast", "Moderate": "Medium",
             "Slow Growing": "Slow"}
RH_LEAF = {"Evergreen": "Evergreen", "Deciduous": "Deciduous",
           "Semi-Deciduous": "Semi-deciduous",
           "Variably deciduous": "Semi-deciduous"}
RH_SUN = {"Sun - Full": "Full sun", "Sun - Morning": "Full sun",
          "Sun - Afternoon": "Full sun", "Hot afternoon sun": "Full sun",
          "Semi-shade": "Partial shade", "Shade - Light": "Partial shade",
          "Under deciduous trees": "Partial shade",
          "Shade": "Shade", "Shade - Deep": "Shade"}
PZA_SUN = {"full sun": "Full sun", "sun": "Full sun",
           "semi shade": "Partial shade", "semi-shade": "Partial shade",
           "half shade": "Partial shade", "morning sun (semi shade)": "Partial shade",
           "afternoon sun (semi shade)": "Partial shade",
           "partial shade": "Partial shade", "shade": "Shade",
           "full shade": "Shade", "deep shade": "Shade"}
RH_SOIL = {"Clay Soil": "Clay", "Loamy - Compost rich Soil": "Loamy",
           "Sandy Soil": "Sandy", "Well-drained": "Well-drained"}
PZA_SOIL = {"sandy": "Sandy", "loam": "Loamy", "clay": "Clay"}
RH_TYPE = {"Tree - Large": "Tree", "Tree - Medium": "Tree",
           "Tree - Small": "Tree", "Shrub - Large": "Shrub",
           "Shrub - Medium": "Shrub", "Shrub - Small": "Shrub",
           "Succulents": "Succulent", "Grasses": "Grass",
           "Bulbs and Rhizomes": "Bulb", "Climbers": "Climber"}
PZA_TYPE = {"tree": "Tree", "shrub": "Shrub", "succulent": "Succulent",
            "grass": "Grass", "bulb": "Bulb", "climber": "Climber",
            "groundcover": "Groundcover", "ground cover": "Groundcover",
            "perennial": "Perennial", "herbaceous perennial": "Perennial", "geophyte": "Bulb"}
RH_USE = {"Groundcover": "Groundcover", "Container Plant": "Container",
          "Specimen": "Feature", "Form Plant": "Feature",
          "Rockeries and retaining walls": "Rockery",
          "Retaining wall blocks": "Rockery",
          "Screen plant - large": "Screen", "Screen plant - medium": "Screen",
          "Screen plant - small": "Screen", "Hedge": "Screen",
          "Hedge - clipped": "Screen", "Wind Barrier": "Screen"}
RH_GARDEN_TYPE_USE = {"Wetland and Marsh Gardens": "Pond edge"}
PZA_FEATURE_USE = {"Feature plant": "Feature", "Hedge/screen": "Screen",
                   "Container plant": "Container", "Groundcover": "Groundcover",
                   "Pot plant": "Container"}
COLOURS = ["White", "Cream", "Yellow", "Orange", "Red", "Pink", "Purple",
           "Blue", "Green", "Brown"]
PZA_COLOUR = {"mauve": "Purple", "lilac": "Purple", "violet": "Purple",
              "purple": "Purple"}
def _short_tail(s: str, key: str, n: int = 110) -> str:
    """_short(), but never cuts off the word that matters (e.g. "toxic"):
    the start is trimmed at a clause break instead."""
    s = re.sub(r"\s+", " ", s).strip()
    m = re.search(key, s, re.I)
    if len(s) <= n or not m or m.end() < n:
        return _short(s, n)
    cut = max((x.end() for x in re.finditer(r"[,;:]\s", s[:m.start()])), default=0)
    return "…" + _short(s[max(cut, m.end() - n):], n)


SEASON_MONTHS = {"spring": ["Sep", "Oct", "Nov"], "summer": ["Dec", "Jan", "Feb"],
                 "autumn": ["Mar", "Apr", "May"], "winter": ["Jun", "Jul", "Aug"]}
BIOME_WORDS = [(r"\bsavann?ah?\b|\bbushveld\b", "Savanna"),
               (r"\bgrassland", "Grassland"), (r"\bforests?\b", "Forest"),
               (r"\bfynbos\b", "Fynbos"), (r"\bsucculent karoo\b", "Succulent Karoo"),
               (r"\bnama[- ]karoo\b", "Nama-Karoo"),
               (r"\balbany thicket\b", "Albany Thicket"),
               (r"\bindian ocean coastal belt\b", "Indian Ocean Coastal Belt"),
               (r"(?<!semi-)(?<!semi )\bdesert\b(?![- ]like)", "Desert")]


def _months_sorted(ms):
    return [m for m in schema.MONTHS if m in set(ms)]


def _join(vals):
    return schema.MULTI_SEP.join(vals)


class Builder:
    """Builds one plant record from its facts."""

    def __init__(self, facts: dict, batch_entry: dict):
        self.name = batch_entry["name"]
        self.synonyms = batch_entry.get("synonyms", [])
        self.rh = facts.get("random_harvest") or {}
        self.pza = facts.get("pza") or {}
        self.rl = facts.get("redlist") or {}
        self.wk = facts.get("witkoppen") or {}
        self.ts = facts.get("treesa") or {}
        self.wkf = self.wk.get("fields", {}) if self.wk else {}
        self.fields: dict[str, Field] = {}
        self.notes: list[str] = []
        self.extra_urls: list[str] = []
        self.poison: list[Evidence] = []      # poison warnings that do not mention dogs (W37)
        sec = self.pza.get("sections", {}) if self.pza else {}
        # each section ends with a full stop, so sentences never run across
        # section boundaries (e.g. a reference list into the next section)
        self.pza_text = " ".join(
            (x.rstrip() if x.rstrip().endswith((".", "!", "?")) else x.rstrip() + ".")
            for x in (sec.get(k, "") for k in ("introduction", "description", "distribution",
                                               "ecology", "growing", "uses", "conservation")) if x.strip())
        self.pza_sent = _sentences(self.pza_text)
        self.rh_sent = _sentences(self.rh.get("description", ""),
                                  self.rh.get("wildlife", ""),
                                  self.rh.get("uses", ""))
        self.rh_attr = self.rh.get("attributes", {}) if self.rh else {}

    # -- helpers --------------------------------------------------------------
    def set(self, key, value, *evidence, note=""):
        self.fields[key] = Field(value, list(evidence), note)

    def rh_ev(self, quote, basis="mapped"):
        return Evidence("rh", basis, _short(quote))

    def pza_ev(self, quote, basis="stated"):
        return Evidence("pza", basis, _short(quote))

    def rl_ev(self, quote, basis="stated"):
        return Evidence("redlist", basis, _short(quote))

    def wk_ev(self, quote, basis="stated"):
        return Evidence("wk", basis, _short(quote))

    def merge(self, key, label, value, ev, risk_rank):
        """Add a lower-priority source's value: fills an Unknown; if it
        disagrees with an existing value, the higher-risk value is kept and
        the conflict is noted (decision R06)."""
        cur = self.fields.get(key)
        if cur is None or cur.value == U:
            self.set(key, value, ev)
            return
        cur.evidence.append(ev)
        if cur.value != value:
            keep = max((cur.value, value), key=lambda v: risk_rank.get(v, -1))
            others = ", ".join(sorted({e.src.upper() for e in cur.evidence[:-1]}))
            note = (f"{label}: sources differ ({others} → {cur.value}; {ev.src.upper()} → {value}); "
                    f"more cautious value {keep} used.")
            cur.value = keep
            cur.note = (cur.note + " " if cur.note else "") + note

    def _small_garden(self):
        """Decision W18: a tree recommended in a small-garden article ->
        Invasive roots risk Low (derived), only if no source gives roots."""
        hits = [(art, q) for art in _small_garden_table()
                for name, q in art["trees"].items()
                if name in [self.name, *self.synonyms]]
        if not hits:
            return
        cur = self.fields.get("invasive_roots")
        sites = ", ".join(sorted({a["site"] for a, _ in hits}))
        if cur is None or cur.value == U:
            for art, q in hits:
                self.extra_urls.append(art["url"])
            self.set("invasive_roots", "Low", *(Evidence(a["url"], "derived", q) for a, q in hits),
                     note=f"Invasive roots derived: recommended for small gardens ({sites}).")
        elif cur.value == "High":
            cur.note = (cur.note + " " if cur.note else "") + \
                (f"Roots: recommended for small gardens ({sites}), but a source says the roots "
                 "are aggressive; High kept.")

    def _pet_reference(self):
        """Decision Q03 (b): genus named in Botha & Penrith (2009) ->
        Pet toxicity 'Mildly toxic' (derived), only for reviewed entries;
        unreviewed genera are flagged and left Unknown."""
        if self.fields.get("pet_toxicity") and self.fields["pet_toxicity"].value != U:
            return
        ref = _pet_table()
        entry = ref["genera"].get(self.name.split()[0])
        if not entry:
            return
        if not entry.get("reviewed"):
            self.notes.append("Pet toxicity: genus named in Botha & Penrith (2009), passage not "
                              "yet reviewed - left Unknown.")
            return
        self.extra_urls.append(ref["url"])
        ev = [Evidence("botha2009", "derived", entry["quote"])]
        note = ("Pet toxicity derived from a genus-level mention (Botha & Penrith 2009, "
                f"dogs and cats): “{_short(entry['quote'], 160)}”.")
        if entry.get("severity_quote"):
            # Decision Q04 (a): deaths/severe poisoning described -> Toxic
            ev.append(Evidence("botha2009", "derived", entry["severity_quote"]))
            note += f" Severity: “{_short(entry['severity_quote'], 160)}”."
        if entry.get("caveat_quote"):
            ev.append(Evidence("botha2009", "derived", entry["caveat_quote"]))
            note += f" The paper adds: “{_short(entry['caveat_quote'], 160)}”."
        self.set("pet_toxicity", entry["value"], *ev, note=note)

    def _poison_warning(self):
        """Decision W37: a source calls the plant poisonous but does not
        mention dogs -> 'Poisonous – dogs not confirmed'. Never replaces a
        value that rests on evidence about dogs or cats."""
        if self.fields["pet_toxicity"].value != U:
            return
        extra = _poison_table().get(self.name)
        if extra and not self.poison:
            self.poison.append(Evidence(extra["src"], "mapped", _short(extra["quote"])))
            who = {"treesa": "Tree SA, "}.get(extra["src"], "")
            self.notes.append(f"Toxicity mentioned ({who}not dog-specific): “{extra['quote']}”.")
        if self.poison:
            self.set("pet_toxicity", POISON_NO_DOGS, *self.poison)

    def _treesa(self):
        """Decision W26: Tree SA summary sentences fill thorns and roots
        (trees only). Read per sentence: "Stipules lack spines. It has
        short, curved, paired spines." is thorny."""
        summ = self.ts.get("summary", "") if self.ts else ""
        if not summ:
            return
        sents = [x.strip() for x in re.split(r"(?<=[.;])\s+", summ) if x.strip()]
        yes = [x for x in sents if re.search(r"\bspines?\b|\bthorns?\b|spinescent|\bprickles?\b", x, re.I)
               and not re.search(r"\bnon-spinescent\b|\black(?:s|ing)? (?:spines|thorns)|\bno (?:spines|thorns)\b|without (?:spines|thorns)|"
                                 r"(?:spines|thorns)[^.]{0,20}\b(?:absent|lacking)\b", x, re.I)]
        no = [x for x in sents if re.search(r"\bunarmed\b|thornless|spineless|\black(?:s|ing)? (?:spines|thorns)\b|"
                                            r"(?:spines|thorns)[^.]{0,20}\b(?:absent|lacking)\b", x, re.I)
              and not re.search(r"\bstipules?\b", x, re.I)]
        # "The fruit may be poisonous to man and dogs"
        dog = next((x for x in sents if re.search(r"\bpoisonous to\b[^.]*\bdogs\b", x, re.I)), None)
        if dog and self.fields["pet_toxicity"].value == U:
            self.set("pet_toxicity", "Toxic", Evidence("treesa", "stated", _short(dog)),
                     note=f"Pet toxicity (Tree SA): “{_short(dog)}”.")
        rank = {"N": 0, "Y": 1}
        if yes:
            self.merge("thorns", "Thorns", "Y", Evidence("treesa", "stated", _short(yes[0])), rank)
        elif no:
            self.merge("thorns", "Thorns", "N", Evidence("treesa", "stated", _short(no[0])), rank)
        r_low = next((x for x in sents if re.search(r"non[- ]?aggressive roots?", x, re.I)), None)
        r_high = next((x for x in sents if re.search(r"(?<!non-)(?<!non )aggressive roots?", x, re.I)), None)
        if r_low:
            self.merge("invasive_roots", "Roots", "Low", Evidence("treesa", "stated", _short(r_low)), LEVEL_RANK)
        elif r_high:
            self.merge("invasive_roots", "Roots", "High", Evidence("treesa", "stated", _short(r_high)), LEVEL_RANK)

    def _witkoppen(self):
        """Decision R06: Witkoppen fills thorns, invasive roots and
        maintenance (spread is handled in _size); toxicity is quoted in
        Notes, and a warning can give the W37 value of Pet toxicity."""
        f = self.wkf
        if not f and not self.wk:
            return
        t = _first_sentence(f.get("Thorns", ""))
        if re.match(r"no thorns", t, re.I):
            self.merge("thorns", "Thorns", "N", self.wk_ev("Thorns: " + t), {"N": 0, "Y": 1})
        elif re.search(r"\bthorns?\b|\bspines?\b|\bprickles?\b", t, re.I):
            self.merge("thorns", "Thorns", "Y", self.wk_ev("Thorns: " + t), {"N": 0, "Y": 1})
        r = _first_sentence(f.get("Roots", ""))
        lifts = re.search(r"\b(?:lift|crack|damage)\w*\b[^.]{0,30}\b(?:paving|walls?|foundations?|pipes?|pools?)|"
                          r"\bbut\b[^.]{0,40}\baggressive", r, re.I) and not re.search(
                              r"\b(?:not|never|won't) (?:lift|crack|damage)", r, re.I)
        if lifts:
            self.merge("invasive_roots", "Roots", "High", self.wk_ev("Roots: " + r, "mapped"), LEVEL_RANK)
        elif re.search(r"\bnot (?:aggressive|invasive)|non[- ]?(?:aggressive|invasive)", r, re.I):
            self.merge("invasive_roots", "Roots", "Low", self.wk_ev("Roots: " + r, "mapped"), LEVEL_RANK)
        elif re.search(r"aggressive|invasive", r, re.I):
            self.merge("invasive_roots", "Roots", "High", self.wk_ev("Roots: " + r, "mapped"), LEVEL_RANK)
        c = f.get("Care", "")
        cm = re.search(r"[^.]*\blow maintenance\b[^.]*\.?", c, re.I)
        if cm:
            self.merge("maintenance", "Maintenance", "Low",
                       self.wk_ev("Care: " + cm.group(0).strip(), "mapped"), LEVEL_RANK)
        tox = _first_sentence(f.get("Poisonous", ""))
        if tox:
            self.notes.append(f"Toxicity (Witkoppen, not dog-specific): “{_short(tox, 110)}”.")
            if not re.search(r"\bnot\b[^.]*\b(?:poison|toxic)|\bnon-?(?:poison|toxic)|^no\b|unknown", tox, re.I):
                self.poison.append(self.wk_ev("Poisonous: " + tox, "mapped"))

    def text_rule(self, key_pattern, value, basis="derived", skip=None):
        """First matching sentence in PZA then RH -> (value, evidence).
        Sentences matching `skip` (a compiled regex) are ignored."""
        keep = lambda xs: [x for x in xs if not (skip and skip.search(x))]
        s = _find(key_pattern, keep(self.pza_sent))
        if s:
            return value, self.pza_ev(s, basis)
        s = _find(key_pattern, keep(self.rh_sent))
        if s:
            return value, self.rh_ev(s, basis)
        return None, None

    def resolve(self, key, label, cands, rank, pick="conservative"):
        """Choose one value from (value, Evidence) candidates.
        1. A source whose own candidates disagree contradicts itself: it is
           set aside for this field (noted). If no other source has a
           value, its most conservative value is used.
        2. Remaining disagreement between sources: lowest-ranked value wins.
        Returns the chosen value (or U)."""
        if not cands:
            self.set(key, U)
            return U
        by_src: dict[str, set] = {}
        for v, e in cands:
            by_src.setdefault(e.src, set()).add(v)
        selfc = [src for src, vals in by_src.items() if len(vals) > 1]
        kept = [c for c in cands if c[1].src not in selfc] or cands
        notes = []
        for src in selfc:
            vals = "; ".join(dict.fromkeys(f"{src.upper()} → {v}" for v, e in cands if e.src == src))
            notes.append(f"{label}: {src.upper()} contradicts itself ({vals}), so "
                         + (f"{src.upper()} is set aside for this field."
                            if kept is not cands else
                            "no other source decides; its most conservative value is used."))
        low = min(kept, key=lambda c: rank[c[0]])
        if len({c[0] for c in kept}) > 1 and kept is not cands or (len({c[0] for c in kept}) > 1 and not selfc):
            notes.append(f"{label}: sources differ (" + "; ".join(
                f"{c[1].src.upper()} → {c[0]}" for c in kept) + f"); {pick} value {low[0]} used.")
        # Deciding evidence first, set-aside evidence after (still cited).
        ev = [c[1] for c in kept] + [c[1] for c in cands if c not in kept]
        self.set(key, low[0], *ev, note=" ".join(notes))
        self._kept = kept
        return low[0]

    # -- fields ---------------------------------------------------------------
    def build(self) -> dict[str, Field]:
        b = self
        b.set("botanical_name", b.name, Evidence("batch", "stated", b.name))
        b._synonyms()
        b._family()
        b._common_names()
        b._plant_type()
        b._leaf_habit()
        b._provinces()
        b._biomes()
        b._highveld()
        b._sun()
        b._frost()
        b._drought()
        b._water()
        b._soil()
        b._size()
        b._shape()
        b._growth()
        b._hedge()
        b._garden_uses()
        b._flowers()
        b._flowering_text_check()
        b._flowering_count()
        b._wildlife()
        b._safety()
        b._witkoppen()
        b._treesa()
        b._pet_reference()
        b._poison_warning()
        b._small_garden()
        b._nursery()
        b._conservation()
        b._inclusion()
        return b.fields

    def _synonyms(self):
        same = lambda s: s.lower().replace("-", " ").strip() == self.name.lower().replace("-", " ")
        syns = [s for s in self.synonyms if not same(s) and s not in RH_SPELLING
                and not s.endswith(COLOUR_FORMS)]
        m = re.search(r"\(=\s*([A-Z][a-z]+ [a-z-]+)\s*\)", self.rh.get("description", ""))
        if m and m.group(1) != self.name and m.group(1) not in syns:
            syns.append(m.group(1))
        for alt in (self.rh.get("matched_name"), self.pza.get("matched_name")):
            if alt and not same(alt) and alt not in syns and alt not in RH_SPELLING and \
                    not alt.endswith(COLOUR_FORMS):
                syns.append(alt)
        ev = [Evidence("batch", "stated", s) for s in syns]
        note = ""
        # Decision R05: if PlantZAfrica titles the page with another name (e.g.
        # Senegalia afra for Senegalia caffra), keep our name, add theirs as a synonym.
        title = re.match(r"([A-Z][a-z]+ [a-z-]+)$", (self.pza.get("page_title") or "").strip())
        if title and not same(title.group(1)) and title.group(1) not in RH_SPELLING and title.group(1) not in syns:
            syns.append(title.group(1))
            ev.append(self.pza_ev(title.group(1)))
            note = (f"Name: PlantZAfrica uses {title.group(1)}; {self.name} is kept "
                    "(the name used by the SANBI Red List).")
        # "Plectranthus fruticosus James": a named selection, not a synonym
        for x in list(syns):
            m = re.fullmatch(re.escape(self.name) + r" ([A-Z][a-z]+)", x)
            if m:
                i = syns.index(x)
                syns.pop(i), ev.pop(i)
                form = f"Garden details are partly for the selection sold as '{m.group(1)}'."
                if form not in note:
                    note = (note + " " + form).strip()
        self.set("synonyms", "; ".join(syns), *ev, note=note)

    def _family(self):
        fam = (self.pza.get("family") or "").strip()
        if not re.fullmatch(r"[A-Z][a-z]+(?:aceae|ae)", fam):
            fam = ""        # e.g. "Common names:" when the page has no Family line
        if re.fullmatch(r"[A-Z]+", self.rl.get("family", "")):        # decision W30
            self.set("family", self.rl["family"].capitalize(), self.rl_ev("Family " + self.rl["family"]))
        elif fam:
            self.set("family", fam, self.pza_ev("Family: " + fam))
        elif self.rh.get("family"):
            f = self.rh["family"].capitalize()
            f = {"Leguminosae": "Fabaceae"}.get(f, f)      # older name of the same family
            self.set("family", f, self.rh_ev("Family " + self.rh["family"], "stated"))
        else:
            self.set("family", U)

    LANG = {"english": "english", "eng": "english", "engl": "english",
            "nsotho": "northern sotho", "ssotho": "sotho", "e": "english",
            "afrikaans": "afrikaans", "afr": "afrikaans", "a": "afrikaans", "af": "afrikaans",
            "zulu": "zulu", "isizulu": "zulu", "z": "zulu",
            "xhosa": "xhosa", "xhoza": "xhosa", "isixhosa": "xhosa", "xho": "xhosa", "x": "xhosa",
            "n sotho": "northern sotho", "north sotho": "northern sotho",
            "northern sotho": "northern sotho", "ns": "northern sotho", "sepedi": "northern sotho",
            "s sotho": "sotho", "south sotho": "sotho", "southern sotho": "sotho",
            "sesotho": "sotho", "sotho": "sotho", "tswana": "tswana", "setswana": "tswana",
            "venda": "venda", "tshivenda": "venda", "v": "venda", "tsonga": "tsonga",
            "xitsonga": "tsonga", "swazi": "siswati", "siswati": "siswati",
            "ndebele": "ndebele", "zul": "zulu", "xh": "xhosa", "swati": "siswati",
            "s": "sotho", "so sotho": "sotho", "t": "tswana",
            "swa": "siswati", "ven": "venda", "pedi": "northern sotho",
            "tsw": "tswana", "setsw": "tswana", "sso": "sotho",
            "sw": "siswati", "ts": "tsonga", "tw": "tswana", "nd": "ndebele",
            "ss": "sotho", "nso": "northern sotho", "sesotho sa leboa": "northern sotho",
            "sesothosa leboa": "northern sotho", "tsonga shangaan": "tsonga",
            "isindebele": "ndebele", "isiswazi": "siswati", "thonga": "tsonga",
            "s sesotho": "sotho", "sepedi sekone dialect": "northern sotho"}

    def _langs(self, raw: str) -> list[str]:
        """"S, Z & Xh." names three languages; anything else is one label."""
        parts = [self._lang(x) for x in re.split(r",|&|/|;|\band\b", raw) if x.strip()]
        known = set(self.LANG.values())
        return parts if len(parts) > 1 and all(x in known for x in parts) else [self._lang(raw)]

    def _lang(self, raw: str) -> str:
        key = re.sub(r"[^a-z ]", " ", raw.lower())
        key = re.sub(r"\s+", " ", key).strip()
        return self.LANG.get(key, key)

    def _common_names(self):
        by_lang: dict[str, list[str]] = {}
        ev = []
        # PZA: "krantz aloe (English), kransaalwyn (Afrikaans), ..."
        cn = re.sub(r"(?<=\w)([’'])\s+s\b", r"\1s", self.pza.get("common_names", ""))
        # Every name before a label belongs to it: "bitter aloe, red aloe (Eng.);
        # bitteraalwyn, bergaalwyn (Afr.)". But a page that opens without an
        # English label ("wild peach, wildeperske (Afr.)") leaves its first names
        # unlabelled, so there only the name(s) next to the label are used.
        segments = re.findall(r"([^()]*)\(([^()]+)\)?", cn)
        has_english = any("english" in self._langs(lab) for _, lab in segments)
        pairs = []
        for k, (seg, lab) in enumerate(segments):
            seg = re.sub(r"\s*\[[^\]]*\]", "", seg).strip(" ,;.)")
            if k == 0 and not has_english:
                seg = seg.rsplit(";", 1)[1] if ";" in seg else seg.rsplit(",", 1)[-1]
            pairs += [(x.strip(), lab) for x in re.split(r"[,;]", seg) if x.strip()]
        for part in pairs:
            names = re.sub(r"^(?:and\s+|[:.\s]+)", "", part[0])
            names = re.sub(r"(?<=\w)- (?=\w)| -(?=\w)", "-", names)      # "coastal- boxwood"
            langs = self._langs(part[1])
            parts = re.split(r"\s+or\s+", names)
            # "White or common arum lily": a one-word alternative shares the
            # head noun, so keep the phrase whole rather than invent a name
            words = [len(x.split()) for x in parts if x.strip()]
            if len(parts) > 1 and min(words) == 1 and max(words) > 1:
                parts = [names]
            parts = [y for x in parts for y in re.split(r"\.\s+(?=[A-Z])", x)]
            for n in parts:
                # "= Asclepias physocarpa (E Mey)": an old botanical name
                for lang in langs if n.strip() and not n.strip().startswith("=") else []:
                    by_lang.setdefault(lang, []).append(n.strip())
        if cn:
            ev.append(self.pza_ev("Common names: " + cn))
        for lang, names in (self.rh.get("common_names") or {}).items():
            # "Yellow or Golden Arum Lily": the colour shares the head noun, keep the phrase whole
            whole = re.fullmatch(r"(?:" + "|".join(COLOURS) + r") or \w+(?: \w+)+", names.strip())
            for n in [names] if whole else re.split(r",|;|\s/\s|\s+or\s+", names):
                n = n.strip(" (") if n.count("(") > n.count(")") else n.strip()
                if n:
                    by_lang.setdefault(self._lang(lang), []).append(n)
        if self.rh.get("common_names"):
            rh_names = "; ".join(v for v in self.rh["common_names"].values() if v)
            # Not shortened: the spot-check verifies each listed name on the RH page.
            ev.append(Evidence("rh", "stated", "Common Names block: " + rh_names))

        def uniq(xs):
            seen, out = set(), []
            for x in xs:
                k = re.sub(r"[\W_]", "", x.lower())   # "Kei-apple" = "Kei apple"
                if k not in seen:
                    seen.add(k)
                    out.append(x)
            return out

        # Decision W26: the Red List's names ("Icena (z), Orange River Aloe (e)")
        # fill only a language that the other sources leave empty.
        rl_names: dict[str, list[str]] = {}
        for n, lab in re.findall(r"([^,()]+?)\s*\(([a-z]+)\)", self.rl.get("common_names", "")):
            if self._lang(lab) in set(self.LANG.values()):
                rl_names.setdefault(self._lang(lab), []).append(n.strip())
        has_other = any(k not in ("english", "afrikaans") for k in by_lang)
        filled = [k for k in rl_names if k not in by_lang and (k in ("english", "afrikaans") or not has_other)]
        for k in filled:
            by_lang[k] = rl_names[k]
        if filled:
            ev.append(self.rl_ev("Common Names " + self.rl["common_names"]))

        en = uniq(by_lang.pop("english", []))
        af = uniq(by_lang.pop("afrikaans", []))
        # A name already given in English is a mislabel elsewhere (unless it is
        # the only name in that language, e.g. "Karee" in both).
        en_keys = {x.lower() for x in en}
        af_only = [x for x in af if x.lower() not in en_keys]
        af = af_only or af
        # "muvhibvela-sha ani" is a page's lost letter ("muvhibvela-shadani")
        for lang, names in by_lang.items():
            by_lang[lang] = [x for x in names if " " not in x or not any(
                y != x and " " not in y and re.fullmatch(re.escape(x).replace("\\ ", "."), y, re.I) for y in names)]
        others = []
        order = ["zulu"] + sorted(by_lang)
        for lang in dict.fromkeys(order):
            names = [x for x in uniq(by_lang.get(lang, [])) if x.lower() not in en_keys]
            for n in names:
                others.append(f"{n} ({lang.title()})")
        for key, val in (("common_en", "; ".join(en)), ("common_af", "; ".join(af)),
                         ("common_other", "; ".join(uniq(others)))):
            if val:
                self.set(key, val, *ev)
            else:
                self.set(key, U)

    def _plant_type(self):
        vals, ev = [], []
        for t in self.rh_attr.get("Plant Type", []):
            v = RH_TYPE.get(t)
            if t == "Groundcovers and Perennials":
                v = None  # resolved from PZA type / garden uses below
                if "Groundcover" in self.rh_attr.get("Garden Uses", []):
                    v = "Groundcover"
            if v and v not in vals:
                vals.append(v)
                ev.append(self.rh_ev("Plant Type: " + t))
        # "Ground Cover" is read last, so it never displaces the main growth form
        for t in sorted(self.pza.get("attributes", {}).get("Plant Type", []),
                        key=lambda x: x.lower() == "ground cover"):
            v = PZA_TYPE.get(t.lower())
            if v and v not in vals:
                vals.append(v)
                ev.append(self.pza_ev("Plant Type: " + t))
        if not vals and "Groundcovers and Perennials" in self.rh_attr.get("Plant Type", []):
            vals = ["Perennial"]
            ev.append(self.rh_ev("Plant Type: Groundcovers and Perennials", "derived"))
        if not vals and not self.rh_attr and self.rh.get("description"):
            first = (_sentences(self.rh["description"]) or [""])[0]
            g = re.search(r"\bis an? [^.]{0,60}?\b(tree|shrub|perennial|succulent)\b", first)
            if g:
                vals = [g.group(1).capitalize()]
                ev.append(self.rh_ev(_short(first), "stated"))
        # decision W38: every member of the grass family is a grass
        if not vals and self.fields["family"].value == "Poaceae":
            vals = ["Grass"]
            ev.append(Evidence("redlist", "derived", "Family " + self.rl.get("family", "Poaceae")))
        self.set("plant_type", _join(vals[:2]) if vals else U, *ev[:2],
                 note="" if len(vals) <= 2 else f"Other types per sources: {', '.join(vals[2:])}")

    def _leaf_habit(self):
        rh = self.rh_attr.get("Evergreen or Deciduous", [])
        if rh and RH_LEAF.get(rh[0]):
            self.set("leaf_habit", RH_LEAF[rh[0]], self.rh_ev("Evergreen or Deciduous: " + rh[0]))
            return
        not_place = r"(?! (?:\w+ )?(?:woodlands?|forests?|bush(?:veld|land)?|savannas?|thickets?|trees\b))"
        for pat, val in ((r"semi-deciduous|semi deciduous", "Semi-deciduous"),
                         (r"\bdeciduous\b" + not_place, "Deciduous"),
                         (r"\bevergreen\b" + not_place, "Evergreen")):
            v, e = self.text_rule(pat, val, "stated")
            if v:
                self.set("leaf_habit", v, e)
                return
        self.set("leaf_habit", U)

    def _taxa_gap(self):
        """True when some of the plant's subspecies have no Red List provinces."""
        taxa = self.rl.get("taxa_pages") or []
        return bool(taxa) and sum(1 for t in taxa if t["provinces"]) < max(
            len(taxa), len(self.rl.get("infraspecific") or []))

    def _provinces(self):
        """Red List (SANBI's assessed distribution) decides when available;
        other sources' extra provinces are noted, not added."""
        def norm(raws):
            out = []
            for raw in raws:
                # "KwaZulu Natal Biome:Grassland Habitat:..." runs on in some RH pages
                raw = re.split(r"\b(?:Biome|Habitat)\s*:", raw)[0].replace("North-West", "North West")
                p = PROVINCE_NAMES.get(raw.strip().lower().rstrip("."))
                if p and p not in out:
                    out.append(p)
            return out
        rh = norm(self.rh.get("distribution", []))
        pza = norm(self.pza.get("attributes", {}).get("SA Distribution", []))
        rl = norm(self.rl.get("provinces", "").split(",")) if self.rl.get("provinces") else []
        order = lambda xs: [p for p in schema.LOOKUPS["province"] if p in xs]
        if rl:
            ev = [Evidence("redlist", "stated", "Provincial distribution: " + self.rl["provinces"])]
            extra = {}
            for src, lst in (("PZA", pza), ("RH", rh)):
                for p in lst:
                    if p not in rl:
                        extra.setdefault(p, []).append(src)
            note = ""
            if extra:
                note = ("Provinces: Red List used; also listed by other sources: " +
                        "; ".join(f"{p} ({'/'.join(v)})" for p, v in extra.items()) + ".")
            taxa = self.rl.get("taxa_pages") or []
            if taxa and self._taxa_gap():
                # Some subspecies have no page or no province list, so the Red
                # List cannot rule a province out: add the other sources' ones.
                rl = rl + [p for p in extra if p not in rl]
                note = note.replace("Red List used; also listed by", "also added from")
            if taxa:                                             # decision W38
                short = lambda t: re.sub(r"^.*?\b((?:subsp|var)\.\s+\S+).*$", r"\1", t["taxon"])
                gp = [short(t) for t in taxa if "Gauteng" in t["provinces"]]
                ev = [Evidence("redlist", "stated", f"{short(t)}: {t['provinces']}") for t in taxa]
                if self._taxa_gap():
                    ev += [self.rh_ev("Distribution: " + ", ".join(self.rh["distribution"]), "stated")] if rh else []
                    ev += [self.pza_ev("SA Distribution: " + ", ".join(
                        self.pza["attributes"]["SA Distribution"]))] if pza else []
                total = len(self.rl.get("infraspecific") or taxa)
                listed = sum(1 for t in taxa if t["provinces"])
                which = (f"{listed} of {total}" if self._taxa_gap() else
                         "both" if len(taxa) == 2 else f"all {len(taxa)}")
                note = (f"Provinces: Red List pages of {which} subspecies/varieties combined"
                        + (" (the rest have no province list)" if self._taxa_gap() else "") + "; "
                        + (f"in Gauteng: {', '.join(gp)}." if gp else "none in Gauteng.")
                        + (" " + note if note else ""))
            self.set("provinces", _join(order(rl)), *ev, note=note)
            return
        found, ev = [], []
        if rh:
            ev.append(self.rh_ev("Distribution: " + ", ".join(self.rh["distribution"]), "stated"))
        if pza:
            ev.append(self.pza_ev("SA Distribution: " + ", ".join(
                self.pza["attributes"]["SA Distribution"])))
        for p in rh + pza:
            if p not in found:
                found.append(p)
        self.set("provinces", _join(order(found)) if found else U, *ev)

    def _biomes(self):
        found, ev = [], []
        for label, key in (("Major habitats", "major_habitats"), (None, "habitat")):
            # "in forests ..., never in grassland"
            text = self.rl.get(key, "")
            scan = re.sub(r",?\s*\b(?:never|not) in \w+", "", text)
            hit = False
            for pat, biome in BIOME_WORDS:
                if text and re.search(pat, scan, re.I) and biome not in found:
                    found.append(biome)
                    hit = True
            if hit:
                ev.append(Evidence("redlist", "stated",
                                   f"{label}: {text}" if label else _short(text)))
        else:
            sources = [("pza", self.pza.get("sections", {}).get("distribution", "")),
                       ("rh", self.rh.get("natural_habitat", ""))]
            for src, text in sources:
                for pat, biome in BIOME_WORDS:
                    # "Aloes can be found in various vegetation types": the genus, not this plant
                    s = _find(pat, [x for x in _sentences(text) if not re.match(
                        rf"{self.name.split()[0]}s\b|Some also grow\b", x)])
                    if s and biome not in found:
                        found.append(biome)
                        ev.append(Evidence(src, "derived", _short(s)))
        order = [b for b in schema.LOOKUPS["biome"] if b in found]
        derived = [b for b, e in zip(found, ev) if e.basis == "derived"] if len(found) == len(ev) else []
        note = ""
        if any(e.basis == "derived" for e in ev):
            note = ("Biomes derived from habitat wording." if all(e.basis == "derived" for e in ev)
                    else "Biomes partly derived from habitat wording"
                         + (f" ({', '.join(derived)})." if derived else "."))
        self.set("biomes", _join(order) if order else U, *ev, note=note)

    def _highveld(self):
        uses = self.rh_attr.get("Garden Uses", [])
        prov = self.fields["provinces"].value
        rl_has = bool(self.rl.get("provinces")) and not self._taxa_gap()
        if "Local to Gauteng" in uses and (not rl_has or "Gauteng" in prov):
            self.set("highveld_native", "Y", self.rh_ev("Garden Uses: Local to Gauteng"),
                     *(self.fields["provinces"].evidence if rl_has else []))
            return
        if prov != U:
            if "Gauteng" in prov:
                self.set("highveld_native", "Y", *self.fields["provinces"].evidence)
            else:
                note = ("Highveld native: RH tags it 'Local to Gauteng' but the Red List "
                        "distribution excludes Gauteng; conservative value N used."
                        if "Local to Gauteng" in uses else "")
                self.set("highveld_native", "N", *self.fields["provinces"].evidence, note=note)
            return
        self.set("highveld_native", U)

    def _sun(self):
        vals, ev = [], []
        for p in self.rh_attr.get("Position", []):
            v = RH_SUN.get(p)
            if v and v not in vals:
                vals.append(v)
            if v:
                ev.append(self.rh_ev("Position: " + p))
        for a in self.pza.get("attributes", {}).get("Aspect", []):
            v = PZA_SUN.get(a.lower())
            if v and v not in vals:
                vals.append(v)
            if v:
                ev.append(self.pza_ev("Aspect: " + a, "mapped"))
        if not vals and not self.rh_attr:
            s = _find(r"\bPlant in (?:full )?sun or semi-shade\b", self.rh_sent)
            if s:
                vals = ["Full sun", "Partial shade"]
                ev.append(self.rh_ev(_short(s), "stated"))
        order = [s for s in schema.LOOKUPS["sun"] if s in vals]
        self.set("sun", _join(order) if order else U, *ev)

    def _frost(self):
        cands = []
        for h in self.rh_attr.get("Hardiness - Frost", []):
            if h in RH_FROST:
                cands.append((RH_FROST[h], self.rh_ev("Hardiness - Frost: " + h)))
        for s in _sentences(self.pza_text):
            s_orig = s
            s = re.sub(r"frost[- ](?:sensitive|tender)(?: and [a-z -]+?)? (?:plants|species|shrubs|perennials|subjects)",
                       "", s, flags=re.I)
            # plain statements that win over the skip words below
            if re.search(r"\bnot (?:frost[- ](?:resistant|hardy|tolerant)|(?:hardy|resistant) to frost)\b", s, re.I):
                cands.append(("Tender", self.pza_ev(s_orig, "mapped")))
                continue
            if re.fullmatch(r"\s*Protect from frost\.?\s*", s) or re.search(r"\bneeds? protection from frost\b(?![^.]{0,20}\b(?:when|while|until|in the first|for the first))", s, re.I):
                cands.append(("Tender", self.pza_ev(s_orig, "mapped")))
                continue
            # "protect the plants against frost"; "a tender to half-hardy perennial"; "may not be
            # frost-hardy in inland gardens"; "suitable for frost-free gardens"
            if (re.search(r"\bcultivation in\b[^.]*\bfrost-free locations\b|\bprotect the plants (?:against|from) frost\b|\btender to half[- ]hardy\b|\bmay not be frost[- ]hardy\b|"
                          r"\brequire a frost-free environment\b|\bneeds to be protected from\b[^.]*\bfrost\b", s, re.I)
                    or re.search(r"\b(?:suitable for|ideal situation|should do well in)\b[^.]*\bfrost[- ]free (?:areas?|gardens?)\b", s, re.I)
                    and not re.search(r"\bbetter\b|\bwithstand|\btolera|\bseeds?\b", s, re.I)):
                cands.append(("Tender", self.pza_ev(s_orig, "mapped")))
                continue
            # "It apparently was not damaged by frost, although ...": one grower's report
            if re.search(r"\bnot damaged by frost\b", s, re.I):
                continue
            # "very sensitive to frost and grows best in frost-free areas"
            if re.search(r"\b(?:very|extremely|highly) (?:sensitive to frost|frost[- ]sensitive)\b", s, re.I) \
                    and not re.search(r"seedling|cutting", s, re.I):
                cands.append(("Tender", self.pza_ev(s_orig, "mapped")))
                continue
            if re.search(r"\b(?:mildly|relatively) frost[- ](?:resistant|hardy|tolerant)|\bwithstand a few degrees below freezing|\bsomewhat frost[- ](?:resistant|hardy|tolerant)|"
                         r"\bfrost\b[^.]{0,60}\b(?:will resprout|dying back and then recover)", s, re.I):
                cands.append(("Moderate", self.pza_ev(s_orig, "mapped")))
                continue
            # "can withstand frost but not a hard freeze"
            if re.search(r"\bfrost\b[^.]{0,15}\bbut not (?:a )?(?:hard|severe|heavy|prolonged)\b", s, re.I):
                cands.append(("Moderate", self.pza_ev(s_orig, "mapped")))
                continue
            # "is half-hardy to frost"; "a semi-hardy evergreen groundcover"; "withstand a few degrees of frost"
            if re.search(r"\bsemi[- ]frost[- ](?:resistant|hardy|tolerant)|\b(?:semi|half)[- ]hardy\b|\bwithstand a few degrees of frost\b", s, re.I):
                cands.append(("Moderate", self.pza_ev(s_orig, "mapped")))
                continue
            # "it occurs in gardens in the Gauteng area, where mild frost occurs": the area's frost
            if re.search(r"\bwhere (?:mild|light|some) frosts? occurs?\b", s, re.I):
                continue
            if re.search(r"\bclimate\b|\bwinters are\b|\brainfall\b", s, re.I) and not re.search(
                    r"\bplants?\b|garden|cultivat|tolera|withstand|surviv|hardy|resist|sensitive|tender", s, re.I):
                continue
            if "frost" not in s.lower() or re.search(
                    r"seedling|cutting|sow|germinat|frost[- ]free|zone", s, re.I):
                continue
            neg = re.search(r"\b(?:not|cannot|can't|won't|doesn't|unable to)\b[^.,;]{0,25}"
                            r"(?:tolerat|withstand|surviv|resist|hardy|handle)[^.,;]{0,20}?"
                            r"(severe |heavy |hard |sharp |extreme )?frost", s, re.I)
            if neg:
                # "will not tolerate severe frost" -> Moderate; "does not tolerate frost" -> Tender
                cands.append(("Moderate" if neg.group(1) or re.match(r"young (?:trees|plants)\b", s, re.I) else "Tender", self.pza_ev(s_orig, "mapped")))
            elif re.search(r"frost[- ]?tender (?:for the first|when (?:very )?young|until established)|"
                           r"(?:severe|heavy|hard) frosts?\b[^.,;]{0,20}\b(?:kill|damage|burn)|"
                           r"frost is (?:absent or light|light or absent)", s, re.I):
                # tender only when young, or hurt only by severe frost
                cands.append(("Moderate", self.pza_ev(s_orig, "mapped")))
            elif re.search(r"frost[- ]?tender|frost[- ]sensitive|sensitive to frost|"
                           r"susceptible to frost|killed by frost|damaged by frost", s, re.I):
                cands.append(("Tender", self.pza_ev(s_orig, "mapped")))
            elif re.search(r"(?:moderate|light|mild|some)(?: degree of)? frost|sensitive to (?:severe|heavy|hard) frost|"
                           r"protect(?:ed)? (?:it )?(?:from|against) (?:severe|heavy|hard) frost", s, re.I):
                cands.append(("Moderate", self.pza_ev(s_orig, "mapped")))
            elif re.search(r"(?:young|new) plants?.{0,40}protect|protect\w* (?:the )?(?:young|new) plants?", s, re.I):
                cands.append(("Moderate", self.pza_ev(s_orig, "derived")))
            elif re.search(r"frost[- ]hardy|frost[- ]resistant|frost[- ]tolerant|\bfrost-? and drought[- ]tolerant|\btolerant of (?:drought and )?frost\b|"
                           r"(?:tolerates?|withstands?|survives?|resistant to) (?:severe |heavy |hard |sharp |extreme )?frost",
                           s, re.I):
                cands.append(("Hardy", self.pza_ev(s_orig, "mapped")))
        # "protect young plants from frost" does not contradict "not resistant to frost"
        if any(v == "Tender" and e.src == "pza" for v, e in cands):
            cands = [(v, e) for v, e in cands if not (e.src == "pza" and e.basis == "derived")]
        self.resolve("frost", "Frost", cands, FROST_RANK)

    def _drought(self):
        cands = []
        for h in self.rh_attr.get("Hardiness - Drought", []):
            if h in RH_DROUGHT:
                cands.append((RH_DROUGHT[h], self.rh_ev("Hardiness - Drought: " + h)))
        if "Drought resistant" in self.pza.get("special_features", []):
            cands.append(("High", self.pza_ev("Special feature: Drought resistant", "mapped")))
        else:
            s = _find(r"(?:very |extremely |highly )?drought[- ](?:tolerant|resistant|hardy)|"
                      r"tolerates? (?:drought|dry conditions)",
                      [x for x in self.pza_sent if not re.search(r"\bnot\b[^.]{0,20}(?:drought|dry)", x, re.I)])
            if s:
                cands.append(("High", self.pza_ev(s, "derived")))
        s = _find(r"\bnot (?:very )?drought[- ](?:tolerant|resistant|hardy)|"
                  r"(?:cannot|can't|does not|doesn't|will not|won't) (?:tolerate|withstand|survive) "
                  r"(?:drought|dry conditions|drying out)|(?:sensitive|susceptible) to drought",
                  [x for x in self.pza_sent if not PROPAGATION.search(x)])
        if s:
            cands.append(("Low", self.pza_ev(s, "mapped")))
        if self.resolve("drought", "Drought", cands, LEVEL_RANK) == U:
            return
        if any(c[1].quote.endswith("Drought Hardy") for c in self._kept):
            f = self.fields["drought"]
            f.note = (f.note + " " if f.note else "") + \
                "RH 'Drought Hardy' read as Medium (RH does not define its scale)."

    def _water(self):
        plant_types = self.rh_attr.get("Plant Type", [])
        rh_dry = "Drought Resistant" in self.rh_attr.get("Hardiness - Drought", [])
        wise = r"(?<!the )water[- ]?wise"
        book = r"\bWaterwise [Gg]ardening\b[^.]{0,30}(?:guide|in South Africa)|Wonderful Waterwise Gardening"
        # Decision A05: a self-contradicting source is set aside only if another source decides
        if "Water Plants" in plant_types and rh_dry and _find(
                wise, [x for x in self.pza_sent if not PROPAGATION.search(x)]):
            self.notes.append("Water needs: RH contradicts itself ('Water Plants' and 'Drought Resistant'), "
                              "so RH is set aside for this field.")
        elif "Water Plants" in plant_types:
            self.set("water", "High", self.rh_ev("Plant Type: Water Plants", "derived"),
                     note="Water needs derived from RH 'Water Plants' category.")
            return
        types = self.pza.get("attributes", {}).get("Plant Type", [])
        if "Aquatic" in types and "Bulb" not in types:
            self.set("water", "High", self.pza_ev("Plant Type: Aquatic", "derived"),
                     note="Water needs derived from PZA plant type 'Aquatic'.")
            return
        # "Keep the soil moist" a sentence or two after sowing/cuttings advice is
        # still about propagation; watering "until established" is not the need
        # of the established plant.
        moist = r"keep(?:s)? (?:the soil )?moist\b"
        regular = r"(?:needs?|requires?|likes?|prefers?) (?:regular|plenty of|ample|lots of) water|(?<!hold )water (?:well|regularly)|^water often\b|\bbe generous with water\b|\bwith moderate water\b"
        nursery = [x for i, x in enumerate(self.pza_sent) if re.search(moist, x, re.I)
                   and not re.search(regular, x, re.I)
                   and any(PROPAGATION.search(y) or re.search(r"\b(?:trays?|glass)\b", y, re.I)
                           for y in self.pza_sent[max(0, i - 3):i + 1])]
        establishing = (r"water well (?:after|when) planting|\bwith a watering can\b|during the first (?:\w+ )?(?:weeks|months)|until (?:well |fully |they are |it is )?established|"
                        r"once (?:they are |it is )?established[^.]{0,30}(?:not need much|little water)")
        not_need = re.compile("|".join([PROPAGATION.pattern, establishing, r"\bsugar\b|\bfine rose\b|\bthe trays?\b", *map(re.escape, nursery)]), re.I)
        v, e = self.text_rule(regular + "|" + moist, "Medium", skip=not_need)
        rh_drought = {RH_DROUGHT[h] for h in self.rh_attr.get("Hardiness - Drought", []) if h in RH_DROUGHT}
        if not v and "Needs Watering" in self.rh_attr.get("Hardiness - Drought", []) \
                and len(rh_drought) == 1:
            v, e = "Medium", self.rh_ev("Hardiness - Drought: Needs Watering", "derived")
        if not v:
            v, e = self.text_rule(r"(?<!the )water[- ]?wise|little water|(?:very )?little watering|"
                                  r"\blow water|minimal water|\b(?:do|does) not (?:require|need) (?:much|a lot of) water\b|once (?:they are |it is )?established[^.]{0,30}not need much",
                                  "Low", skip=re.compile(PROPAGATION.pattern + r"|\bsugar\b|" + book, re.I))
        dry = _find(r"dry out completely between water", self.rh_sent + self.pza_sent)
        if dry and v in ("Medium", U, None, ""):          # "Water well but let the soil dry out completely"
            v, e = "Low", Evidence("rh" if dry in self.rh_sent else "pza", "derived", _short(dry))
        if not v and self.fields.get("drought") and self.fields["drought"].value == "High":
            v, e = "Low", Evidence(self.fields["drought"].evidence[0].src, "derived",
                                   "Drought tolerance High: " + self.fields["drought"].evidence[0].quote)
        if v:
            self.set("water", v, e, note=f"Water needs derived: “{_short(e.quote, 90)}”.")
        else:
            self.set("water", U)

    def _soil(self):
        vals, ev = [], []
        for s in self.rh_attr.get("Soil", []):
            v = RH_SOIL.get(s)
            if v and v not in vals:
                vals.append(v)
                ev.append(self.rh_ev("Soil: " + s))
        for s in self.pza.get("attributes", {}).get("Soil type", []):
            v = PZA_SOIL.get(s.lower())
            if v and v not in vals:
                vals.append(v)
                ev.append(self.pza_ev("Soil type: " + s, "mapped"))
        for pat, val in ((r"(?:any|most|wide range of|variety of|all) (?:types of )?soils?|"
                          r"not fussy about soil|\badaptable\b[^.]{0,30}\bsoils?\b|\bsoils?\b[^.]{0,30}\badaptable\b", "Adaptable"),
                         (r"\bclay\b", "Clay"),
                         (r"marsh(?! poker)|waterlogged|wetland|boggy", "Wet / marshy"),
                         (r"moist soil|damp soil", "Moist")):
            if val in vals:
                continue
            # "do not like to grow in heavy clay soils"; "until the cuttings show new growth"
            v, e = self.text_rule(pat, val, "stated", skip=re.compile(
                r"\bseed can be sown\b|\b(?:do|does|will) not (?:like|grow|do well|tolerate)[^.]{0,40}\bclay\b|\buntil the cuttings?\b|"
                r"\b(?:not|never|unless|avoid|cannot|don't|without)\b[^.]{0,40}(?:waterlog|marshy|boggy)|\bwaterlogged soil will kill\b", re.I)
                if val in ("Clay", "Wet / marshy", "Moist") else None)
            if v and re.search(r"soil|grow|plant|thriv|tolerat", e.quote, re.I):
                vals.append(v)
                ev.append(e)
        order = [s for s in schema.LOOKUPS["soil"] if s in vals]
        self.set("soil", _join(order) if order else U, *ev)
        w = self.fields.get("water")
        if "Wet / marshy" in order and w and w.value == "Low" and w.evidence[0].quote.startswith("Drought tolerance High"):
            self.set("water", U)          # a drought tag alone does not make a marsh plant water-wise (W30)

    def _size(self):
        num = r"(\d+(?:[.,]\d+)?)"
        unit = r"\s*(cm|mm|m(?:et(?:re|er)s?)?)\b"
        def to_m(x, u):
            x = float(x.replace(",", "."))
            return round(x / 100, 2) if u == "cm" else round(x / 1000, 3) if u == "mm" else x
        rng = num + r"\s*(cm|mm|m(?:et(?:re|er)s?)?)?\s*(?:to|-|–)\s*" + num + unit   # "40cm to 1m", "3 to 8 m"

        def range_m(m):
            """(lo, hi) in metres from a rng match; lo takes hi's unit if it has none."""
            lo_u = m.group(2) or m.group(4)
            return to_m(m.group(1), lo_u), to_m(m.group(3), m.group(4))

        heights, spreads = [], []
        # RH "Size 3 to 8 m" -> height (RH uses Size for mature height).
        raw = self.rh.get("size_text", "")
        if not raw:                                   # "Size: up to 4 to 6m"
            g = re.search(r"\bSize:?\s*up to \d+(?:\.\d+)? to \d+(?:\.\d+)?\s*m\b", self.rh.get("description", ""))
            raw = g.group(0) if g else ""
        if not raw:                      # "Size: to 1m"
            d0 = self.rh.get("description", "")
            m = re.search(r"\bSize:?\s*(?:to|about|climbs? (?:up )?to|flowering stems? up to)\s*" + num + unit, d0, re.I) or \
                re.search(r"\bSize:?\s*\.\d+\s*(?:to|-|–)\s*" + num + unit, d0, re.I) or \
                re.search(r"\bplants?,? " + rng + r" in height\b", d0, re.I)
            raw = m.group(0) if m else ""
        st = re.sub(r"(?<![\d.])\.(?=\d)", "0.", raw)      # ".3 to 1.3m"; quoted as written
        # "Size: 1m or as tall as its support": a climber with no stated maximum
        # "Size: 1.5 x 1m" -> height x spread; "20cm as groundcover / 2m as climber"
        desc_rh = self.rh.get("description", "")
        hw = None if st else re.search(r"\bSize:?\s*" + num + r"\s*m?\s*[x×]\s*" + num + r"\s*m\b", desc_rh)
        if hw:
            heights.append((None, to_m(hw.group(1), "m"), self.rh_ev(hw.group(0), "stated")))
            spreads.append((None, to_m(hw.group(2), "m"), self.rh_ev(hw.group(0), "stated")))
        two = re.search(r"\bSize:?\s*" + num + unit + r" as (?:a )?groundcover\s*/\s*" + num + unit + r" as (?:a )?climber", desc_rh)
        support = re.search(r"\bSize[^.]{0,20}\bor as tall as (?:its|the) support", self.rh.get("description", ""), re.I)
        m = re.search(rng, st)
        one = None if m else re.search(num + unit, st, re.I)
        types = str(self.fields["plant_type"].value)
        if two:
            heights.append((to_m(two.group(1), two.group(2)), to_m(two.group(3), two.group(4)),
                            self.rh_ev(two.group(0), "stated")))
        elif one and to_m(one.group(1), one.group(2)) > 10 and not re.search(r"Tree|Climber", types):
            self.notes.append(f"Height: RH's “{st}” is not plausible for this plant type (probably a typing "
                              "error), so it is not used.")
        elif m and range_m(m)[1] > 15 and not re.search(r"Tree|Climber|Shrub", types):
            self.notes.append(f"Height: RH's “{st}” is not plausible for this plant type (probably a typing "
                              "error), so it is not used.")
        elif m and range_m(m)[0] > range_m(m)[1]:
            self.notes.append(f"Height: RH's “{st}” is not a valid range (probably a typing error), so it is not used.")
        elif m:
            heights.append((*range_m(m), self.rh_ev(raw, "stated")))
        else:
            m = re.search(r"(?:up to\s*)?" + num + unit, st, re.I)
            if m:
                v = to_m(m.group(1), m.group(2))
                heights.append((v, None, self.rh_ev(support.group(0), "stated")) if support
                               else (None, v, self.rh_ev(raw, "stated")))
        whole = re.compile(r"\b(?:trees?|shrubs?|plants?|grass(?:es)?|climbers?|clumps?|bush(?:es)?|"
                           r"specimens?|creepers?|groundcovers?|(?<!semi-)succulents?|shrublets?|it)\b", re.I)

        def whole_plant(sent, start):
            """True if the size at `start` describes the whole plant, not a
            flower, leaf, fruit, bulb... (nearest preceding noun decides; a part
            noun right after the size, e.g. "20-30 mm wide flower petals", also
            rules it out)."""
            if PARTS.match(sent.strip()):      # "Roots fleshy ... 10 mm in diameter"
                return False
            if re.search(r"\b(?:short[- ]stemmed|stemless)\b[^.]{0,15}$", sent[:start], re.I):
                return False                   # "short stemmed up to 15 cm high"
            if re.search(r"\bis an? [^.]{0,40}\bbulb,? (?:that|which) $", sent[:start + 0].rsplit("grow", 1)[0], re.I):
                return True                    # "is a summer-growing bulb, that grows up to 1.2 m tall"
            if re.search(r"\bperennial with tuberous roots that grows $", sent[:start]):
                return True
            after = sent[start:start + 60]
            m_after = re.search(r"\b(?:mm|cm|m|metres?)\b([\s\w-]{0,25}?)\b" + PARTS.pattern[2:-2] + r"\b",
                                after, re.I)
            if m_after and not re.search(r"\b(?:tall|high|in height)\b|\bm with\b", after[:m_after.end()], re.I):
                return False
            before = sent[:start]
            if "Climber" in str(self.fields["plant_type"].value) and re.search(
                    r"\bstems\b[^.\w]*$", before):
                return True                    # "sends up tall strong stems - 3 to 5 m ... high"
            parts = [m.end() for m in PARTS.finditer(before)]
            if not parts:
                return True
            plants = [m.end() for m in whole.finditer(before)]
            return bool(plants) and max(plants) > max(parts)

        def widen(sent):
            """"... a height of 2-5 m but ... it can grow up to 20 m in height":
            a larger maximum in the same sentence widens the range."""
            lo, hi, ev = heights[-1]
            for x in re.finditer(r"\bup to\s*(?:about\s*)?" + num + r"\+?" + unit +
                                 r"[^.,;]{0,15}?\b(?:high|tall|in height)\b", sent, re.I):
                if whole_plant(sent, x.start()) or re.search(r"\bstems\b[^.\w]*\d[^.]*$", sent[:x.start()]) \
                        and "Climber" in str(self.fields["plant_type"].value):
                    hi = max(hi, to_m(x.group(1), x.group(2)))
            # "a shrub 2-3 m tall or single-stemmed, well-branched tree, 6-10 m tall"
            for x in re.finditer(r"\btree\b[^.\d]{0,12}" + rng + r"\s*(?:tall|high|in height)\b", sent, re.I):
                hi = max(hi, range_m(x)[1])
            # "typically ... 100-130 mm, it can reach up to 450 mm in favourable growing conditions"
            for x in re.finditer(r",\s*(?:but )?it can reach up to\s*" + num + unit + r"\s+in favourable\b", sent, re.I):
                hi = max(hi, to_m(x.group(1), x.group(2)))
            # "usually 3-5 m, but sometimes reaches 8 m"; "in forests it can be a 9 to 15 m tree"
            for x in re.finditer(r"\b(?:sometimes|occasionally)\s+(?:reach\w*|grow\w*)\s+(?:up\s+)?(?:to\s+)?" + num +
                                 unit + r"|\bcan be an? \d+(?:\s*(?:to|-|–)\s*)" + num + unit + r"\s+tree\b"
                                 r"|\bbut (?:may |can |it may |it can )?(?:reach(?:es)?|grows?(?: up)? to|grow as high as)\s*"
                                 + num + unit, sent, re.I):
                g = [y for y in x.groups() if y]
                hi = max(hi, to_m(g[0], g[1]))
            # "up to 5 m in height, but can reach a height of 20 m in dry forest areas"
            for x in re.finditer(r"\bbut can reach a height of\s*" + num + unit, sent, re.I):
                hi = max(hi, to_m(x.group(1), x.group(2)))
            # "usually 4-7 m in height, can reach 12 m depending on the climatic conditions"
            for x in re.finditer(r",\s*can reach\s*" + num + unit + r"\s+depending\b", sent, re.I):
                hi = max(hi, to_m(x.group(1), x.group(2)))
            for x in re.finditer(r"\bheights? of up to\s*" + num + unit, sent, re.I):
                hi = max(hi, to_m(x.group(1), x.group(2)))
            heights[-1] = (lo, hi, ev)

        words = {w: str(i) for i, w in enumerate(
            "one two three four five six seven eight nine ten".split(), 1)}

        garden_notes, garden_heights = [], []
        for s in self.pza_sent[:60]:
            quoted = s
            s = re.sub(r"\b(" + "|".join(words) + r")(?= met(?:re|er)s?\b)",
                       lambda m: words[m.group(1).lower()], s, flags=re.I)      # "four metres wide"
            if PROPAGATION.search(s) or re.search(r"cut (?:back|down)|prun|trim|top-dress", s, re.I) \
                    or re.search(r"\bspac(?:ing|ed)\b|\bapart\b|\bholes?\b", s, re.I) \
                    or re.match(r"\d", s) or re.search(r"\bcliffs?\b|\bconfused with\b|"
                                 r"\bsaplings?\b|\bone of the (?:smallest|largest) bulbs\b", s, re.I):
                continue
            s = re.sub(r"\d[\d\s.,–-]*m(?:et(?:re|er)s?)?\s+(?:above sea level|a\.?s\.?l)", "", s)
            s = re.sub(r"(?<=\d) (?=\d{3}\s*mm\b)", "", s)      # "100–1 200 mm high" -> 1200 mm
            # the size of a cutting, a flower head or a pot is not the size of the plant
            if re.search(r"\btruncheons?\b|\bthe panicle is\b|\bbigger pots\b", s, re.I):
                continue
            # growth measurements and stem thickness are not plant sizes
            if re.search(r"\bin (?:one|two|three|four|five|\d+) (?:years?|seasons?)\b", s, re.I) and \
                    re.search(r"growth to a height|have (?:subsequently )?attained", s, re.I):
                continue
            s = re.sub(r"\b(?:between|from) " + num + r"(\s*(?:cm|mm|m))? (?:and|to) (?=\d)", r"\1\2 to ", s)
            # the stem, a fruit, or one year's growth: not the size of the plant
            if re.search(r"^The stem of this plant\b|^They are oblong\b|\bif all lobes develop\b|\bheight of \d+ m within a year\b", s):
                continue
            hit = False
            # "a shrub or small tree, 1-3 x 1 m" (height x spread, metres only)
            xm = re.search(num + r"\s*m?\s*(?:-|–|to)\s*" + num + r"\s*m?\s*[x×]\s*" + num +
                           r"(?:\s*(?:-|–|to)\s*" + num + r")?\s*m(?:etres)?\b", s)
            # "an evergreen shrub of up to 3.5 x 1.5 m", "mature size of 2.5 x 3 metres"
            x1 = None if xm else re.search(r"(?:up to|size of|about|can grow to)\s*" + num + r"\s*m?\s*[x×]\s*" + num +
                                           r"\s*m(?:etres)?\b", s, re.I)
            if x1 and whole_plant(s, x1.start()):
                heights.append((None, to_m(x1.group(1), "m"), self.pza_ev(quoted)))
                spreads.append((None, to_m(x1.group(2), "m"), self.pza_ev(quoted)))
                continue
            if xm and whole_plant(s, xm.start()):
                heights.append((to_m(xm.group(1), "m"), to_m(xm.group(2), "m"), self.pza_ev(quoted)))
                lo, hi = xm.group(3), xm.group(4)
                spreads.append((to_m(lo, "m") if hi else None, to_m(hi or lo, "m"), self.pza_ev(quoted)))
                widen(s)
                continue
            # "ranges from a 2 m spiny shrub to a 16 m robust tree"
            rg = re.search(r"\branges from an? " + num + unit + r" (?:\w+ )?(?:shrub|tree) to an? " + num + unit
                           + r" (?:\w+ )?tree\b", s, re.I)
            if rg:
                heights.append((to_m(rg.group(1), rg.group(2)), to_m(rg.group(3), rg.group(4)), self.pza_ev(quoted)))
                continue
            # "climb up to 3 m ..., best used as a shrub of up to 1.5 m high"
            cm = re.search(r"\bclimb\w*\s+(?:up\s+)?(?:to\s+)?(?:about\s+)?" + num + unit, s, re.I)
            if cm:
                heights.append((None, to_m(cm.group(1), cm.group(2)), self.pza_ev(quoted)))
            # "seldom exceeds 4m in height and has a spread of about the same"
            same = re.search(r"\bexceeds?\s*" + num + unit + r" in height and has a spread of about the same", s, re.I)
            if same:
                v = to_m(same.group(1), same.group(2))
                heights.append((None, v, self.pza_ev(quoted)))
                spreads.append((None, v, self.pza_ev(quoted)))
                continue
            # a sedge's culms are the plant ("The stems (... culms) are 1-3 m tall")
            # "Under ideal conditions the culms may attain 1.2 m in height"
            top = re.search(r"\bculms may attain " + num + unit + r" in height\b", s, re.I)
            if top and "Grass" in str(self.fields["plant_type"].value):
                heights.append((None, to_m(top.group(1), top.group(2)), self.pza_ev(quoted)))
                continue
            # "supports a dense ... crown (18 m high, 20 m wide)"
            crown = re.search(r"\bcrown \(" + num + unit + r" high, " + num + unit + r" wide\)", s, re.I)
            if crown:
                heights.append((None, to_m(crown.group(1), crown.group(2)), self.pza_ev(quoted)))
                spreads.append((None, to_m(crown.group(3), crown.group(4)), self.pza_ev(quoted)))
                continue
            culm = re.search(r"\bculms\)?\s+are\s+" + rng + r"\s+tall", s, re.I)
            if culm and "Grass" in str(self.fields["plant_type"].value):
                heights.append((*range_m(culm), self.pza_ev(quoted)))
                continue
            hm = re.search(rng + r"[^.]{0,25}?\b(?:high|tall|in height)\b", s, re.I) or \
                re.search(r"\bvar(?:y|ies) in height\s*(?:from|between)?\s*" + rng, s, re.I) or \
                re.search(r"\bheights? of\s*(?:up to\s*|about\s*)?" + rng, s, re.I) or \
                re.search(r"\bshorter in height, commonly " + rng, s, re.I)
            if hm and whole_plant(s, hm.start()):
                heights.append((*range_m(hm), self.pza_ev(quoted))); hit = True
                widen(s)
            elif not hm:
                hm = re.search(r"(?:up to|reaches?|reaching|grows? to|of)\s*(?:about\s*)?" + num + unit +
                               r"[^.]{0,15}?\b(?:high|tall|in height)\b", s, re.I) or \
                    re.search(r"\bheights? of\s*(?:up to\s*|about\s*|approximately\s*|±\s*)?" + num + unit, s, re.I) or \
                    re.search(r",\s*" + num + unit + r"\s+high,? and (?=\d[\d.,]*\s*(?:mm|cm|m) wide)", s, re.I)
                if hm and whole_plant(s, hm.start()):
                    heights.append((None, to_m(hm.group(1), hm.group(2)), self.pza_ev(quoted))); hit = True
                    widen(s)
                elif not hm:
                    hm = re.search(r"\bvar(?:y|ies) in height\b[^.]{0,40}?\bto\s*(?:about\s*)?" + num + unit, s, re.I) or \
                        re.search(r"\b(?:trees?|shrubs?) of (?:about|up to)\s*" + num + unit + r"(?! (?:wide|across))", s, re.I)
                    if hm:
                        heights.append((None, to_m(hm.group(1), hm.group(2)), self.pza_ev(quoted))); hit = True
            if re.search(r"\b(?:tall|high)\b[^.]{0,20}\bas (?:much in diameter|wide)\b", s, re.I) \
                    and hm and whole_plant(s, hm.start()):   # "1 m tall and as much in diameter"
                spreads.append((heights[-1][0], heights[-1][1], self.pza_ev(quoted)))
                continue
            # "They are large, 12-40 cm in diameter, star-shaped" is the flowers;
            # "main branches up to 50 mm in diameter" is thickness
            if re.match(r"(?:They|These) are\b[^.]*\b(?:star-shaped|covered (?:by|with|in)\b[^.]*\bhairs)\b", s) or \
                    re.match(r"Dividing\b", s) or \
                    re.search(r"\bbranches (?:up to )?" + num + unit + r" in diameter", s, re.I):
                continue
            sm = re.search(r"spread(?:ing|s)? (?:of\s*|to\s*|is\s*)?(?:up to\s*|about\s*|approximately\s*)?" + rng, s, re.I) or \
                re.search(rng + r"(?![^.]{0,20}\b(?:and|with) a spread)(?:(?!\b(?:tall|high)\b)[^.]){0,20}?\b(?:wide|across|spread(?!ing|s)|in diameter)", s, re.I)
            if sm and whole_plant(s, sm.start()):
                spreads.append((*range_m(sm), self.pza_ev(quoted))); hit = True
            elif not sm:
                sm = re.search(r"(?:up to\s*)?" + num + unit + r"[^.]{0,10}?\b(?:wide|across|in diameter)", s, re.I) or \
                    re.search(r"spread(?:ing|s)? (?:of\s*|to\s*|is\s*)?(?:up to\s*|about\s*|approximately\s*)?" + num + unit, s, re.I)
                if sm and whole_plant(s, sm.start()):
                    spreads.append((None, to_m(sm.group(1), sm.group(2)), self.pza_ev(quoted))); hit = True
            gkey = re.compile(r"highveld|gauteng|johannesburg|in (?:a |the )?(?:domestic |home )?gardens?|cultivation", re.I)
            if hit and gkey.search(s):
                # Decision A07 (b): the garden/Highveld figure is the one in the
                # clause that names the garden or Highveld ("...up to 10 m in the
                # wild, but usually 4 to 5 metres in Highveld areas" -> 5 m).
                clause = next(c for c in re.split(r",?\s+but\s+|;\s*|,\s+while\s+", s)
                              if gkey.search(c))
                clause = re.sub(r"\bwith a spread of.*", "", clause)
                gm = list(re.finditer(rng, clause)) or list(re.finditer(num + unit, clause))
                if gm and not re.search(r"wide|across|spread|diameter",
                                        clause[gm[-1].end():gm[-1].end() + 20], re.I):
                    g = gm[-1]
                    garden_heights.append((range_m(g)[1] if g.re.groups >= 4 else
                                           to_m(g.group(1), g.group(2)), self.pza_ev(quoted)))
                else:
                    garden_notes.append(f"Size in gardens/Highveld (PZA): “{_short(s, 260)}”")
        self.notes.extend(garden_notes)
        if garden_heights:
            self.set("garden_height_max", min(h for h, _ in garden_heights),
                     *(e for _, e in garden_heights))
        else:
            self.set("garden_height_max", U)
        # Decision R06: Witkoppen fills spread only ("... by 3 - 5 m"); its
        # heights (incl. bracketed exceptional maxima) are not used.
        size = _first_sentence(self.wkf.get("Size", ""))
        bm = re.search(r"\b(?:by|x)\s+(.*)$", size)
        if bm:
            part = re.sub(r"\s+", " ", bm.group(1))
            r2 = re.search(rng, part)
            if r2:
                spreads.append((*range_m(r2), self.wk_ev("Size: " + size)))
            else:
                m1 = re.search(num + unit, part)
                if m1:
                    v = to_m(m1.group(1), m1.group(2))
                    spreads.append((v, v, self.wk_ev("Size: " + size)))
        # Plausibility floor: a "plant" spread under 5 cm or height under 3 cm
        # is a flower/fruit size whose noun was in an earlier sentence
        # ("They are very small, about 3 mm in diameter").
        spreads = [i for i in spreads if (i[1] is None or i[1] >= 0.05)]
        heights = [i for i in heights if (i[1] is None or i[1] >= 0.03)]
        # No South African plant stands over 60 m: a larger figure is a cliff or an error.
        heights = [i for i in heights if (i[1] or 0) <= 60]
        def combine(items, kmin, kmax, label):
            if not items:
                self.set(kmin, U)
                self.set(kmax, U)
                return
            mins = [i[0] for i in items if i[0] is not None]
            maxs = [i[1] for i in items if i[1] is not None]
            ev = [i[2] for i in items]
            note = ""
            if len({(i[0], i[1]) for i in items}) > 1:
                note = (f"{label}: sources differ (" + "; ".join(dict.fromkeys(
                    f"{i[2].src.upper()} {i[0] if i[0] is not None else '?'}–{i[1] if i[1] is not None else '?'} m" for i in items)) +
                    "); widest range used.")
            # widest range: another source's maximum can be below this minimum
            self.set(kmin, min(mins + maxs) if mins else U, *ev)
            self.set(kmax, max(maxs) if maxs else U, *ev, note=note)
        combine(heights, "height_min", "height_max", "Height")
        combine(spreads, "spread_min", "spread_max", "Spread")

    def _shape(self):
        rules = [(r"\bweeping\b|\bdrooping\b|\bpendulous\b", "Weeping"),
                 (r"mat[- ]forming|forms? (?:a )?(?:dense )?mats?|\bforming (?:dense |loose )?mats\b|carpet", "Mat-forming"),
                 (r"\bclimb|scrambl|rambling|twining|creeper", "Climbing"),
                 (r"\bclump|tufted|tuft[- ]forming|tussock|forms? (?:dense )?tufts?", "Clumping"),
                 (r"flat[- ]topped|flat top|umbrella|spreading crown|wide[- ]spreading|spreading", "Spreading"),
                 (r"\brounded\b|\bround(?:ed)? crown|\bdome\b|\bdome-shaped\b|\bbushy\b", "Rounded"),
                 (r"\bupright\b|\berect\b|columnar", "Upright")]
        rh_desc = _sentences(self.rh.get("description", ""))
        desc = _sentences(self.pza.get("sections", {}).get("description", ""))
        parts = re.compile(r"flower|spike|lea(?:f|ves)|branchlet|inflorescence|raceme|panicle|"
                           r"seed|pod|fruit|head|petal|stamen|catkin|stem|stalk|root|rhizome|"
                           r"corolla|lobe|tip|margin|apex|blade|corm|bunch|spray|cluster|\bbuds?\b", re.I)
        # about another plant: "Interplant with clump-forming plants such as ..."
        companion = re.compile(r"\binter-?plant|\bcompanion|\bcombined? with|\bplant (?:it )?(?:together )?with\b", re.I)
        whole = re.compile(r"\s*(?:\w+\s+){0,2}?(?:crown|canopy|habit|form|tree|shrub|plants?|bush|growth|clumps? of plants)\b", re.I)
        # "an element of a bush clump", "planted in clumps": planting, not habit
        not_habit = re.compile(r"(?:bush|forest|tree)\s+clumps?|(?:planted|grown|plant them)\s+in\s+clumps?|"
                               r"\bin\s+(?:bush\s+)?clumps\b", re.I)

        common = [c.strip().lower() for c in str(self.fields.get("common_en").value
                  if self.fields.get("common_en") else "").split(";") if c.strip()]

        val_of = dict(rules).get

        def form_find(pat, sents):
            """First sentence where pat describes the whole plant, not a part
            ("pendulous flower spikes", "the flowers are … pendulous", "lobes
            spreading" are not plant forms) or a planting style."""
            for sent in sents:
                if companion.search(sent):
                    continue
                # "The bulb is typically large, brown and rounded", "Aloe chabaudii
                # inflorescences are ... rounded to spreading": a part, not the plant
                if re.match(r"(?:The |Its )?(?:(?:individual|mature|young|basal|\w+ly) )?(?:leaves|leaf blades?|leaflets|flowers?|fruits?|"
                            r"bulbs?|corms?|inflorescences?|racemes?|branches|branchlets|stems?|roots?|bark|pods?|petals|(?:[\w-]+ ){0,4}blooms)\b(?! (?:tree|shrub|plant))", sent, re.I) or \
                        re.match(r"[A-Z](?:[a-z]+|\.) [a-z-]+ (?:inflorescences?|flowers|leaves|racemes?) (?:is|are)\b", sent):
                    continue
                # one of several subspecies, another plant, or an occasional habit
                if re.search(r"^Some of the branches\b|\berect hairs\b|\b\d+ clumps\b|\bsubspecies\b[^.]*\brecogni[sz]ed\b|\bthe latter\b|\bsometimes scrambling\b|"
                             r"\bcarpet (?:of|display)\b[^.]*\bflowers\b|\bcircle of clumps\b|\bclumps of needle-like branches\b|^subspecies\b|\bas well as Weeping\b|"
                             r"\bpendulous,?\b[^.]{0,60}\bflowers\b", sent, re.I) and not re.search(
                                 r"\bspreading (?:succulent|shrub|plant|groundcover)\b", sent, re.I):
                    continue
                if re.search(r"\brounded berry\b|\bslightly drooping,[^.]*\bleaves\b", sent, re.I):
                    continue
                if pat.startswith("mat[") and re.search(r"\bcarpet of\b[^.]*\bflowers\b", sent, re.I):
                    continue
                if val_of(pat) == "Rounded" and re.search(r"\b(?:shrub|tree), somewhat rounded\b", sent):
                    return sent
                # a garden form, a weed warning, or cliff growth, not the habit
                if re.search(r"\blow-growing form of\b|\bcaused major problems\b|\bmore or less as a\b", sent, re.I):
                    continue
                # "The leaves are ..., with base tapered to rounded"
                if re.match(r"The (?:leaves|flowers|fruits?|stems)\b", sent) and re.search(r"\bbase\b[^.]{0,20}\brounded\b", sent):
                    continue
                # "They are ... graceful and drooping": the subject is the part
                # named in the sentence before (leaves, flowers)
                if re.match(r"(?:In general, )?(?:They|These|Their|Its)\b", sent, re.I):
                    continue
                for m in re.finditer(pat, sent, re.I):
                    if re.search(r"(?:ribs|spokes) of an $", sent[:m.start()]):
                        continue
                    # "bright-green, upright, fern-like foliage"
                    if re.match(r"(?:upright|erect),? [\w-]+ foliage", sent[m.start():], re.I):
                        continue
                    if re.search(r"\b(?:sedge|grass) that forms $", sent[:m.start()]):
                        return sent      # "sedge that forms clumps of bare, green stems"
                    # "This plant forms a bushy clump of tough, cylindrical leaves"
                    if re.search(r"\bplant forms an? (?:\w+ )?$", sent[:m.start()], re.I) \
                            and re.match(r"clump of\b", sent[m.start():], re.I):
                        return sent
                    # "grows in thick, bushy, slightly untidy clumps"
                    if re.search(r"\bgrows? in\b(?:[\s\w-]*,)?[^.,]{0,30}(?:,[^.,]{0,30})?$", sent[:m.start()], re.I) \
                            and re.match(r"clumps\b(?! of)", sent[m.start():], re.I) \
                            and not re.search(r"\bin\s+(?:bush\s+|forest\s+)?$", sent[:m.start()], re.I):
                        return sent
                    if re.search(r"common name|known as|called", sent[max(0, m.start() - 40):m.start()], re.I):
                        continue
                    # the plant's own common name ("the drooping agapanthus is ...")
                    if any(sent[m.start():].lower().startswith(cn) for cn in common if len(cn.split()) > 1):
                        continue
                    # "The leaves have a drooping habit"
                    if re.search(r"\b(?:leaves|leaflets|flowers|branchlets) (?:have|has|with) an? $", sent[:m.start()], re.I):
                        continue
                    if whole.match(sent[m.end():m.end() + 40]):
                        if not_habit.search(sent[max(0, m.start() - 25):m.end() + 15]):
                            continue
                        return sent      # "rounded crown", "clumps of plants"
                    if parts.search(sent[m.end():m.end() + 30]):
                        continue
                    if parts.search(sent[max(0, m.start() - 40):m.start()]):
                        continue
                    if not_habit.search(sent[max(0, m.start() - 25):m.end() + 15]):
                        continue
                    return sent
            return None

        # "rambling shrub that has a rounded shape": a named shape is the clearest wording
        s = form_find(r"\brounded shape\b", rh_desc)
        if s:
            self.set("shape", "Rounded", self.rh_ev(s, "derived"),
                     note=f"Shape derived: “{_short(s, 90)}”.")
            return
        for pat, val in rules:
            s = form_find(pat, rh_desc)
            if s:
                self.set("shape", val, self.rh_ev(s, "derived"),
                         note=f"Shape derived: “{_short(s, 90)}”.")
                return
            s = form_find(pat, desc)
            if s:
                self.set("shape", val, self.pza_ev(s, "derived"),
                         note=f"Shape derived: “{_short(s, 90)}”.")
                return
        # a crown named elsewhere on the PlantZAfrica page
        for pat, val in ((r"\b(?:with|has|have) an? (?:[\w-]+,? ){0,2}rounded crown\b", "Rounded"),
                         (r"\b(?:with|has|have|on) an? (?:[\w-]+,? ){0,2}spreading crown\b", "Spreading")):
            s = _find(pat, [x for x in self.pza_sent if not PROPAGATION.search(x)])
            if s:
                self.set("shape", val, self.pza_ev(s, "derived"),
                         note=f"Shape derived: “{_short(s, 90)}”.")
                return
        self.set("shape", U)

    def _growth(self):
        cands = []
        for g in self.rh_attr.get("Growth Rate", []):
            if g in RH_GROWTH:
                cands.append((RH_GROWTH[g], self.rh_ev("Growth Rate: " + g)))
        for pat, val in ((r"slow[- ]growing|grows? (?:very )?slowly|slow grower", "Slow"),
                         (r"moderate(?:ly)?[- ](?:(?:fast|quick)[- ])?growing|moderate growth|\bmedium fast (?:grow)", "Medium"),
                         (r"fast[- ]growing|grows? (?:fast|quickly|rapidly)|quick[- ]growing|rapid growth", "Fast")):
            s = _find(pat, [x for x in self.pza_sent if not re.search(
                r"\bfruits\b[^.]{0,60}\bgrow|\bvariegated\b|\bcultivars?\b|\bforms include\b|erroneous perception|\bnot as (?:fast|slow)|\bfor rapid growth\b", x, re.I)])
            if s:
                cands.append((val, self.pza_ev(s)))
                break
        self.resolve("growth_rate", "Growth rate", cands, GROWTH_RANK, pick="slower")

    def _hedge(self):
        uses = self.rh_attr.get("Garden Uses", [])
        feats = self.pza.get("special_features", [])
        good_ev, types = [], set()
        if "Hedge - clipped" in uses:
            types.add("Formal"); good_ev.append(self.rh_ev("Garden Uses: Hedge - clipped"))
        if "Hedge" in uses:
            types.add("Informal"); good_ev.append(self.rh_ev("Garden Uses: Hedge"))
        for u in uses:
            if u.startswith("Screen plant") or u in ("Security barrier", "Wind Barrier"):
                types.add("Screen"); good_ev.append(self.rh_ev("Garden Uses: " + u))
        if "Hedge/screen" in feats:
            good_ev.append(self.pza_ev("Special feature: Hedge/screen", "mapped"))
            if not types:
                types.add("Screen")
        s = _find(r"(?:excellent|good|ideal|useful|suitable|popular|impenetrable|dense|informal|formal|clipped)[^.]{0,30}hedg|"
                  r"hedg\w*[^.]{0,30}(?:plant|screen)|used (?:as|for) (?:a )?hedg|makes? (?:a )?(?:good |fine )?hedge",
                  [x for x in self.pza_sent + self.rh_sent if not re.search(r"\bnot\b[^.]{0,30}hedg", x, re.I)])
        if s:
            good_ev.append(Evidence("pza" if s in self.pza_sent else "rh", "stated", _short(s)))
            if re.search(r"clipp|\bformal\b|\btrim|\bshap|\bneat hedge", s, re.I):
                types.add("Formal")
            if re.search(r"\binformal\b", s, re.I):
                types.add("Informal")
            if re.search(r"\bsecurity (?:hedge|barrier)", s, re.I):
                types.add("Screen")
        bad = _find(r"\bnot\b[^.]{0,30}hedg", self.pza_sent + self.rh_sent)
        if bad and not good_ev:
            self.set("hedge", "Poor", Evidence("pza" if bad in self.pza_sent else "rh", "stated", _short(bad)))
            self.set("hedge_type", schema.NA)
            return
        if good_ev:
            self.set("hedge", "Good", *good_ev)
            order = [t for t in ("Formal", "Informal", "Screen") if t in types]
            self.set("hedge_type", _join(order) if order else U, *good_ev)
        else:
            self.set("hedge", U)
            self.set("hedge_type", U)

    def _garden_uses(self):
        vals, ev = [], []
        for u in self.rh_attr.get("Garden Uses", []):
            v = RH_USE.get(u)
            if v and v not in vals:
                vals.append(v); ev.append(self.rh_ev("Garden Uses: " + u))
        for u in self.rh_attr.get("Garden type", []):
            v = RH_GARDEN_TYPE_USE.get(u)
            if v and v not in vals:
                vals.append(v); ev.append(self.rh_ev("Garden type: " + u))
        for f in self.pza.get("special_features", []):
            v = PZA_FEATURE_USE.get(f)
            if v and v not in vals:
                vals.append(v); ev.append(self.pza_ev("Special feature: " + f, "mapped"))
        for pat, val in ((r"(?<!dotted )\bborders?\b", "Border"), (r"\brocker(?:y|ies)\b|\brock[- ]gardens?\b", "Rockery"),
                         (r"\bcontainers?\b|\bpots?\b|\btubs?\b", "Container"),
                         (r"\bgroundcover\b|ground cover", "Groundcover"),
                         (r"\bponds?\b|water's edge|water features?", "Pond edge")):
            if val in vals:
                continue
            # pots and bags for seedlings, and borders on a map, are not garden uses
            s = _find(pat, [x for x in self.pza_sent + self.rh_sent if not NOT_GARDEN_USE[val].search(x)
                            or GOOD_IN_POT.search(x)] if val in NOT_GARDEN_USE else self.pza_sent + self.rh_sent)
            if s and re.search(r"garden|plant|grow|use|suit|ideal|excellent|good", s, re.I):
                vals.append(val)
                ev.append(Evidence("pza" if s in self.pza_sent else "rh", "stated", _short(s)))
        order = [g for g in schema.LOOKUPS["garden_use"] if g in vals]
        self.set("garden_uses", _join(order) if order else U, *ev)

    def _flowers(self):
        vals, ev = [], []
        for c in [y for x in self.pza.get("attributes", {}).get("Flower colour", [])
                  for y in x.split("/")]:        # "Mauve/Lilac"
            cl = c.strip().lower()
            v = PZA_COLOUR.get(cl) or next((x for x in COLOURS if x.lower() == cl), None)
            if v and v not in vals:
                vals.append(v)
        if self.pza.get("attributes", {}).get("Flower colour"):
            ev.append(self.pza_ev("Flower colour: " + ", ".join(self.pza["attributes"]["Flower colour"])))
        rh_desc = self.rh.get("description", "")
        for cn in str(self.fields["common_en"].value).split(";"):      # "Blue Buffalo Grass"
            rh_desc = re.sub(re.escape(cn.strip()), " ", rh_desc, flags=re.I)
        # tagged "White - Cream", but the text says "masses of blue daisies" and
        # never white or cream: the text describes the flower, so it is used
        said = re.search(r"\b(blue|yellow|orange|red|pink|purple|green) (?:daisies|flowers)\b", rh_desc, re.I)
        for tag in self.rh_attr.get("Flower colour", []):
            if tag == "White - Cream" and not vals and said and len(self.rh_attr["Flower colour"]) == 1 \
                    and not re.search(r"\bwhit|\bcream", rh_desc, re.I):
                vals.append(said.group(1).capitalize())
                ev.append(self.rh_ev(said.group(0), "stated"))
                self.notes.append(f"Flower colour: RH's tag says White - Cream but its text says “{said.group(0)}”; "
                                  "the text is used.")
                continue
            if tag == "White - Cream":
                picks = [c for c in ("White", "Cream") if re.search(c.lower(), rh_desc, re.I)] or ["White"]
            elif tag == "Blue and shades of purple":
                picks = [c for c in ("Blue", "Purple") if re.search(
                    r"\bblue\b(?![- ]green)" if c == "Blue" else r"purple|mauve|lilac|violet", rh_desc, re.I)] \
                    or (["Purple"] if "Purple" in vals or any(
                        re.search(r"\bflowers?\b[^.]*\b(?:purple|mauve|lilac|violet)\b", x, re.I)
                        and not re.search(r"\bblue\b", x, re.I) for x in self.pza_sent) else ["Blue"])
            else:
                picks = [tag.split()[0].capitalize()]
            for v in picks:
                if v in COLOURS and v not in vals:
                    vals.append(v)
            ev.append(self.rh_ev("Flower colour: " + tag))
        if not vals:
            s = _find(r"inconspicuous|insignificant", self.pza_sent + self.rh_sent)
            if s:
                vals = ["Inconspicuous"]
                ev.append(Evidence("pza" if s in self.pza_sent else "rh", "stated", _short(s)))
        if not vals:
            # no colour field anywhere: "The umbels of greenish-yellow flowers appear from ..."
            word = r"(?:creamy|cream|white|whitish|greenish|green|yellowish|yellow|orange|red|reddish|pink|pinkish|purple|purplish|mauve|blue)"
            m = re.search(r"\b(" + word + r"(?:(?:[- ]| to | or | and )(?:(?:pale|light|deep|dark|bright) )?" + word + r")*),?(?: [\w-]+ed)? flowers\b",
                          self.rh.get("description", ""), re.I)
            if m:
                root = {"creamy": "Cream", "whitish": "White", "greenish": "Green", "yellowish": "Yellow",
                        "reddish": "Red", "pinkish": "Pink", "purplish": "Purple", "mauve": "Purple"}
                vals = [root.get(w.lower(), w.capitalize()) for w in re.findall(word, m.group(1), re.I)]
                ev.append(self.rh_ev(m.group(0), "stated"))
        order = [c for c in schema.LOOKUPS["flower_colour"] if c in vals]
        self.set("flower_colour", _join(order) if order else U, *ev)

        months = (self.rh.get("calendar") or {}).get("flowering", [])
        if months:
            self.set("flowering_months", _join(_months_sorted(months)),
                     self.rh_ev("Flowering calendar: " + ", ".join(months), "stated"))
            return
        seasons = self.pza.get("attributes", {}).get("Flowering season", [])
        ms = []
        for s in seasons:
            ms += SEASON_MONTHS.get(s.lower(), [])
        # PZA splits summer in two; January counts when both halves are listed
        half = {x.lower() for x in seasons} & {"early summer", "late summer"}
        ms += [m for m, on in (("Dec", "early summer" in half), ("Jan", len(half) == 2),
                               ("Feb", "late summer" in half)) if on]
        if ms:
            self.set("flowering_months", _join(_months_sorted(ms)),
                     self.pza_ev("Flowering season: " + ", ".join(seasons), "derived"),
                     note="Flowering months derived from PZA seasons (Sep–Nov spring, "
                          "Dec–Feb summer, Mar–May autumn, Jun–Aug winter).")
        else:
            self.set("flowering_months", U)

    def _flowering_text_check(self):
        """The calendar decides (owner rule), but months in a page's text that
        fall outside it are noted. If the nursery's own text and calendar do
        not overlap at all and nothing else decides, the months are Unknown."""
        have = self.fields["flowering_months"].value
        if have == U:
            return
        cal = bool((self.rh.get("calendar") or {}).get("flowering"))
        listed = set(have.split(schema.MULTI_SEP))
        spans = self._flowering_spans()
        if spans and not cal:
            # months stated in the text beat months worked out from seasons
            ms = _months_sorted(sorted({m for x in spans for m in x[2]}))
            self.set("flowering_months", _join(ms), *[
                (self.rh_ev if src == "RH" else self.pza_ev)(s, "stated") for src, _, _, s in spans])
            self.notes = [n for n in self.notes if not n.startswith("Flowering months derived from PZA seasons")]
            return
        for src, span, said, _ in spans:
            if said <= listed:
                continue
            if src == "RH" and not said & listed and not self.pza:
                self.set("flowering_months", U)
                self.notes.append(f"Flowering: RH contradicts itself (calendar → {have}; text → {span}) "
                                  "and no other source decides, so the months are Unknown.")
                return
            self.notes.append(f"Flowering: {src} text says {span}; RH's flowering calendar is used.")

    def _flowering_spans(self):
        """[(source, "Nov–Apr", {months}, sentence)] stated in the text."""
        full = list(calendar.month_name)[1:]
        mon = "(" + "|".join(full) + ")"
        pat = re.compile(r"\b(?:flowers?|flowering|blooms?|sprays)\b(?:(?!fruit|seed|berr|pod|follow)[^.;]){0,110}?\b"
                         + mon + r"\s*(?:to|until|through to|-|–)\s*(?:\w+ )?" + mon + r"\b", re.I)
        out = []
        for src, sents in (("RH", self.rh_sent), ("PZA", self.pza_sent)):
            for s in sents:
                if PROPAGATION.search(s) or re.search(r"\bsubsp\b|\bprun|versus|\bplanted\b|follows? the flowers", s, re.I):
                    continue
                m = pat.search(s)
                if not m:
                    continue
                a, b = full.index(m.group(1).capitalize()), full.index(m.group(2).capitalize())
                span = f"{full[a][:3]}–{full[b][:3]}"
                if not any(x[:2] == (src, span) for x in out):
                    out.append((src, span, {full[(a + i) % 12][:3] for i in range((b - a) % 12 + 1)}, s))
        return out

    def _flowering_count(self):
        months = self.fields["flowering_months"].value
        self.set("flowering_count", U if months == U else len(months.split(schema.MULTI_SEP)))

    def _wildlife(self):
        # "very little attraction in restios for insects"; "The honey-bee does not visit the flowers"
        allsent = [x for x in self.pza_sent + self.rh_sent if not re.search(
            r"\blittle attraction\b|\bnot been established what pollinates\b|\b(?:honey-?)?bees? (?:do|does) not visit\b", x, re.I)]
        def src_of(s):
            return "pza" if s in self.pza_sent else "rh"
        feats = self.pza.get("special_features", [])
        # Pollinators
        # A larval host ("host plant of ... butterflies") is not a pollinator
        # statement, and wind pollination does not count.
        s = _find(r"\b(?:attract|draw|visited by|pollinated by|loved by|popular with|favoured by|"
                  r"feeds?|food for)\w*\b[^.]{0,50}\b(?:bees?|honeybees?|butterfl\w+|insects?|moths?|pollinators?)\b|"
                  r"\b(?:bees?|honeybees?|butterflies|insects|moths)\b[^.]{0,40}\b(?:visit|pollinat|"
                  r"attracted|love|collect|buzz)\w*|(?:flowers?|nectar|scent)[^.]{0,40}\b(?:bees?|insects?)\b",
                  [x for x in allsent if not re.search(r"\bwind\b|\bfruit and insect[- ]eating birds\b|\bruled out honey-?bees\b|\bcannot be said with certainty\b|\bhave not yet noticed\b|\bseeds are (?:much )?favoured by insects\b|larva|caterpillar|host plant|butterfly-(?:like|shaped)|\bscale insects\b", x, re.I)])
        f = next((x for x in feats if re.search(r"bee|butterfl|insect|pollinat", x, re.I)), None)
        if f:
            self.set("pollinators", "Y", self.pza_ev("Special feature: " + f, "mapped"))
        elif s:
            self.set("pollinators", "Y", Evidence(src_of(s), "stated", _short(s)))
        else:
            self.set("pollinators", U)
        # Butterfly host
        host = re.compile(r"larval (?:food|host)|host plant|(?:food|host) (?:plant )?(?:for|to) (?:the )?(?:larvae|caterpillars?)|"
                          r"caterpillars? of|larvae of|butterfly host|host to|host, among others, to", re.I)
        cand = [x for x in allsent if host.search(x) and not PARASITE.search(x) and not CITATION.search(x)
                and not re.search(r"\blarvae of the pollinating wasp\b|\bLeaves are food for caterpillars during\b|\bfeeds the host plant\b|\bcatalou?gue|\bfield guide\b|\bcarried to the nest\b|\bgrip onto\b|"
                                  r"\blarvae of (?:the )?(?:(?!butterfl)[^.])*\bmoths?\b", x, re.I)
                and not (re.search(r"moths?\b", x, re.I) and not re.search(r"butterfl", x, re.I))]
        named = [x for x in cand if self._butterfly_species(x) != U]
        s = named[0] if named else (cand[0] if cand else None)
        tag = "Butterfly Host" in self.rh_attr.get("Garden Uses", [])
        if s or tag:
            ev = [Evidence(src_of(s), "stated", _short(s, 420))] if s else []
            if tag:
                ev.append(self.rh_ev("Garden Uses: Butterfly Host"))
            self.set("butterfly_host", "Y", *ev)
            self.set("butterfly_species", self._butterfly_species(s) if s else U, *ev)
        else:
            self.set("butterfly_host", U)
            self.set("butterfly_species", "")
        # Birds
        vals, ev = [], []
        rules = [("Nectar", r"(?:sunbird|nectar[- ]feeding bird|bird\w*).{0,60}nectar|nectar.{0,60}(?:sunbird|bird)|nectivorous birds|"
                            r"pollinated by sunbirds|attract\w*[^.]{0,40}\bsunbirds\b|\bsunbirds\b[^.]{0,30}\battracted|"
                            r"\bflowers contain nectar that attracts\b[^.]*\bbird species\b"),
                 ("Fruit", r"(?:fruits?|berr(?:y|ies)).{0,60}(?:eaten|enjoyed|relished|favoured|attract\w*|food)[^.]{0,40}\bbirds?\b|"
                           r"\bbirds?\b.{0,60}(?:eat|feed on|enjoy|relish|love)\w*[^.]{0,30}(?:fruits?|berr(?:y|ies))|fruit[- ]eating birds"),
                 ("Seed", r"seed[- ]eating birds|\bbirds?\b.{0,50}(?:eat|feed on)\w*[^.]{0,20}seeds?|seeds?.{0,40}eaten by birds|\bbirds who relish the seeds\b"),
                 ("Nesting", r"\bnest(?:ing|s)?\b")]
        # not about this plant (its mistletoe), or a denial ("Birds do not find
        # the nectar-filled flowers inviting")
        birdsent = [x for x in allsent if not PARASITE.search(x) and not re.search(
            r"\bin other [a-z]+s?\b,? such as|\bseem to mimic\b|\bbirds? (?:do|does|are|will) not\b|\bnot\b[^.]{0,20}\b(?:eaten|visited) by birds", x, re.I)]
        for val, pat in rules:
            pool = birdsent if val != "Nectar" else [
                # nectar for insects that feed insect-eating birds is not bird nectar
                x for x in birdsent if not re.search(
                    r"nectar[^.]{0,60}insect[^.]{0,60}insectivorous|\bin specific cases\b", x, re.I)]
            s = _find(pat, pool)
            if s and (val != "Nesting" or re.search(r"bird|weaver|sites?", s, re.I)):
                vals.append(val)
                ev.append(Evidence(src_of(s), "stated", _short(s)))
        # Decision Q02 (c): a plant that attracts insects offers food to
        # insect-eating birds. Derived, so noted and capped at Medium.
        note = ""
        s = _find(r"attract\w*[^.]{0,60}\binsects?\b|\binsects?\b[^.]{0,30}attract\w*|"
                  r"insect[- ]eating birds? visit|insectivorous birds that visit",
                  [x for x in allsent if not CITATION.search(x) and not re.search(r"\bscale insects\b", x, re.I)])
        if s:
            vals.append("Insects")
            ev.append(Evidence(src_of(s), "derived", _short(s)))
            note = f"Birds 'Insects' derived: “{_short(s, 90)}”."
        order = [b for b in schema.LOOKUPS["birds"] if b in vals]
        self.set("birds", _join(order) if order else U, *ev, note=note)

    @staticmethod
    def _butterfly_species(s: str) -> str:
        """Butterfly names as the source gives them; Unknown if none named."""
        s = s.replace("Charaxesachaemenes", "Charaxes achaemenes")       # missing space in the source
        sci = r"\s*\(\s*([A-Z][a-z]+ [a-z]+(?: (?:subsp\. )?[a-z]+)?)\s*\)"
        # "one of the beautiful Charaxes butterflies"; "Charaxes butterflies use it as a host plant"
        g = re.search(r"\bone of the (?:[a-z]+ )?([A-Z][a-z]+) butterflies\b|\b([A-Z][a-z]+) butterflies use it as a host", s)
        if g:
            return f"{g.group(1) or g.group(2)} butterflies (species not named)"
        # "the larval host plant of the butterfly Aloeides trimenii southeyae (Southey's Copper)"
        g = re.search(r"\bhost plant of the butterfly ([A-Z][a-z]+(?: [a-z]+){1,2}) \(([^)]+)\)", s)
        if g:
            return f"{g.group(2)} ({g.group(1)})"
        # "The larvae of Deudorix antalis (the Brown Playboy butterfly) feed on"
        g = re.search(r"\blarvae of ([A-Z][a-z]+ [a-z]+) \(the ([^)]+?) butterfly\)", s)
        if g:
            return f"{g.group(2)} ({g.group(1)})"
        # "larval host plant of 3 species of butterfly - Silver-barred Charaxes, Morant's Orange and the Apricot playboy"
        g = re.search(r"\bspecies of butterfly\s*[-–:]\s*([A-Z][^.()]*)", s)
        if g:
            names = [re.sub(r"^the ", "", x.strip()) for x in re.split(r",|\band\b", g.group(1)) if x.strip()]
            if all(re.fullmatch(r"[A-Z][\w’'-]+(?: [\w’'-]+){1,3}", x) for x in names):
                return "; ".join(names)
        # "larvae of the African Leopard butterfly and Common Orange Tip butterfly"
        g = re.search(r"\blarvae of the ((?:[A-Z][\w’'-]+ ){1,3})butterfly and (?:the )?((?:[A-Z][\w’'-]+ ){1,3})butterfly", s)
        if g:
            return f"{g.group(1).strip()}; {g.group(2).strip()}"
        # a list: "the following butterflies feed on ...: the citrus swallowtail (Papilio demodocus), ..."
        after = re.search(r"\bfollowing butterflies\b[^:]*:(.*)", s)
        if after:
            m = re.findall(r"(?:^|,|\band\b)\s*(?:the )?([A-Za-z][\w’'-]+(?: [\w’'-]+){1,2})" + sci, after.group(1))
            if len(m) == after.group(1).count("("):       # every name was read
                return "; ".join(f"{a[0].upper() + a[1:]} ({b})" for a, b in m)
        m = re.findall(r"\b([A-Z][a-z-]+(?: [A-Za-z][a-z-]+){1,2})" + sci, s) or \
            re.findall(r"\bincluding the ([a-z]+ [a-z]+)" + sci, s)
        # "the Natal Barred Blue butterfly (Spindasis natalensis)": four words
        four = re.search(r"\b(?:The )?((?:[A-Z][a-z-]+ ){3})butterfly" + sci, s)
        if four and len(m) == 1 and m[0][1] == four.group(2):
            m = [(four.group(1).strip().removeprefix("The "), four.group(2))]
        m = [x for x in m if not x[0].endswith("moth")]
        m = [(a[0].upper() + a[1:], b) for a, b in
             re.findall(r"\bthe ([a-z]+ [a-z]+ butterfly)" + sci, s) if not a.startswith("of ")] + m
        if m:
            return "; ".join(f"{a} ({b})" for a, b in m)
        # "such as the Leucochitonea levubu (white-cloaked skipper) and Abantis tettensis (...)"
        m = re.findall(r"\b([A-Z][a-z]+ [a-z]+) \(((?:[a-z][a-z-]+ ){1,3}(?:skipper|blue|swallowtail|acraea))\)", s)
        if m:
            return "; ".join(f"{b[0].upper() + b[1:]} ({a})" for a, b in m)
        # "host plant for the Common Fig Tree Blue and the Lesser Fig Tree Blue butterflies"
        nm = r"((?:[A-Z][\w’'-]+ ?){2,5})"
        # "host plant to a number of butterfly species, including the Bush Bronze, Mocker Blue ... and the ..."
        lst = re.search(r"\bbutterfl(?:y species|ies),? including (?:the )?([A-Z][^.()]*)", s)
        if lst:
            names = [re.sub(r"^the ", "", x.strip()) for x in re.split(r",|\band\b", lst.group(1)) if x.strip()]
            if len(names) > 1 and all(re.fullmatch(r"[A-Z][\w’'-]+(?: [A-Z][\w’'-]+){1,3}", x) for x in names):
                return "; ".join(names)
        m = re.search(r"\b(?:for|of|to) the " + nm + r" and the " + nm + r"\s*butterfl", s)
        if m:
            return f"{m.group(1).strip()}; {m.group(2).strip()}"
        m = re.search(r"\b[Hh]ost(?: plant)?(?:, among others,)? to (?:the )?" + nm + r"\s*[Bb]utterfl", s)
        if m:
            return m.group(1).strip().removesuffix(" Butterfly")
        # "host plant to the Apricot and Brown Playboy Butterflies"; "is the host plant of the Club-tailed Emperor."
        m = re.search(r"\bhost plant to the ([A-Z][a-z]+) and ([A-Z][a-z]+) ([A-Z][a-z]+) [Bb]utterflies\b", s)
        if m:
            return f"{m.group(1)} {m.group(3)}; {m.group(2)} {m.group(3)}"
        m = re.search(r"\bis the host plant of the ([A-Z][\w-]+ [A-Z][a-z]+)\s*\.?\s*$", s)
        if m:
            return m.group(1)
        # "The African Leopard Butterfly uses the Dovyalis genus as host plants"
        m = re.search(r"\bThe ((?:[A-Z][a-z]+ ){2,3})[Bb]utterfly uses the \w+ genus as host", s)
        if m:
            return m.group(1).strip()
        # "members of the Nymphallidae butterfly family": a family, no species
        m = re.search(r"\bmembers of the ([A-Z][a-z]+idae) butterfly family\b", s)
        if m:
            return f"{m.group(1)} butterflies (species not named)"
        m = re.search(r"\bhost plant of the ((?:[A-Z][a-z]+ ){2,3})butterly\b", s)      # (sic)
        if m:
            return m.group(1).strip()
        m = re.search(r"\b[Bb]oth the ((?:[A-Z][a-z-]+ ?){1,3}) and the ((?:[A-Z][a-z-]+ ?){1,3}) butterfl", s)
        if m:
            return f"{m.group(1).strip()}; {m.group(2).strip()}"
        for m in re.finditer(r"(?=\b(?:of|for) the ((?:[\w-]+ ){0,5}?[\w-]+) (butterfl(?:y|ies))\b)", s):
            if not re.search(r"\bcommon orange and black\b|\b(?:many|several|various|some|other|following|larvae|caterpillars?|of|for)\b",
                             m.group(1), re.I):
                # "the Yellow Pansy and Gaika Blue butterflies": two full names
                two = re.fullmatch(r"([A-Z][\w-]+(?: [A-Z][\w-]+)+) and ([A-Z][\w-]+(?: [A-Z][\w-]+)+)", m.group(1))
                return f"{two.group(1)}; {two.group(2)}" if two else f"{m.group(1)} {m.group(2)}"
        return U

    def _safety(self):
        allsent = self.pza_sent + self.rh_sent
        def src_of(s):
            return "pza" if s in self.pza_sent else "rh"
        # Pet toxicity: strict - only explicit dog/pet statements.
        s = _find(r"(?:toxic|poisonous|harmful)[^.]{0,40}\b(?:dogs?|pets?|cats?)\b|"
                  r"\b(?:dogs?|pets?)\b[^.]{0,40}(?:toxic|poisonous)", allsent)
        if s:
            val = "Mildly toxic" if re.search(r"mild|slightly", s, re.I) else "Toxic"
            self.set("pet_toxicity", val, Evidence(src_of(s), "stated", _short(s)))
        else:
            self.set("pet_toxicity", U)
            p = _find(r"\b(?:is|are|be|considered|reputedly|may be|can be)\s+(?:\w+\s+)?(?:poisonous|toxic)\b|"
                      r"\bcontains?\b[^.]{0,40}\btoxi",
                      [x for x in allsent if not re.search(r"poisoning|antidote|treat|\bnot (?:known to be )?(?:poisonous|toxic)\b", x, re.I)])
            if p:
                self.notes.append(f"Toxicity mentioned (not dog-specific): “{_short_tail(p, "toxi|poison")}”.")
                self.poison.append(Evidence(src_of(p), "mapped", _short(p)))
            elif "Poisonous" in self.pza.get("special_features", []):
                self.notes.append("Toxicity mentioned (not dog-specific): PlantZAfrica lists it as “Poisonous”.")
                self.poison.append(self.pza_ev("Special feature: Poisonous", "mapped"))
            else:
                p = _find(r"\bpoisonous (?:properties|latex|sap|parts|leaves|seeds|fruits?|bulbs?|roots?)\b",
                          [x for x in self.pza_sent + self.rh_sent if not re.search(r"\bfamily\b|not poisonous", x, re.I)])
                if p:
                    self.notes.append(f"Toxicity mentioned (not dog-specific): “{_short_tail(p, 'poison')}”.")
                    self.poison.append(Evidence(src_of(p), "mapped", _short(p)))
                elif "Poisonous Plant" in self.rh.get("tags", []):
                    self.notes.append("Toxicity mentioned (not dog-specific): Random Harvest tags it “Poisonous Plant”.")
                    self.poison.append(self.rh_ev("Tag: Poisonous Plant"))
        # Thorns
        # plural/adjective forms only: "hook-thorn", "sweet thorn" are names
        s = _find(r"\bthorns\b|\bthorny\b|\bspines\b|\bspiny\b|\bprickles\b|\bprickly\b|\bbranchlets\b[^.]*\bspine-tipped\b",
                  [x for x in allsent if not re.search(
                      r"\b(?:no|not|without|never)\b[^.]{0,20}(?:thorn|spin|prickl)|\bwithout\b[^.]{0,40}\bspines\b|thornless|spineless|unarmed|"
                      r"(?:thorns|spines|prickles)[^.]{0,20}\b(?:absent|lacking)\b|"
                      r"\black(?:s|ing)? (?:the |any )?(?:thorns|spines|prickles)\b|"
                      r"\b(?:most of them|(?:most|many|other) species)\b|\binflorescence its prickly\b|\bbracts with long spines\b|\bif all lobes develop\b|"
                      r"\b(?:fruits?|follicles)\b[^.]*\bcovered (?:with|in) (?:(?:soft|blunt) )?(?:spines|prickles|spiny bristles)\b|"
                      r"\bthorny (?:\w+ )?(?:bushveld|bush|woodlands?|thickets?|scrub|vegetation|savannas?)\b", x, re.I)])
        self.set("thorns", "Y" if s else U,
                 *( [Evidence(src_of(s), "stated", _short(s))] if s else []),
                 note=f"Thorns: “{_short(s, 110)}”." if s and re.search(
                     r"hardly noticeable|barely noticeable|very small[^.]{0,30}(?:spines|thorns)", s, re.I) else "")
        n = None if s else _find(r"\black(?:s|ing)? (?:the |any )?(?:thorns|spines)\b", allsent)
        if not s and not n:                  # "succulent stems, spineless and leafless"
            n = _find(r"\bspineless\b[^.]{0,30}\bstems\b|\bstems\b[^.]{0,30}\bspineless\b", allsent)
        if n:                                # "leaves ... lack the spines common on most Aloe"
            self.set("thorns", "N", Evidence(src_of(n), "stated", _short(n)))
        # Roots
        s = _find(r"non[- ]?(?:aggressive|invasive) root|roots?(?: system)? (?:are|is) (?:not |non[- ]?)(?:aggressive|invasive)|"
                  r"(?:does|do|has|have)(?: not|n't)(?: have)? (?:an? )?(?:aggressive|invasive) root|"
                  r"\bno (?:aggressive|invasive) roots?|root[- ]?system is not (?:aggressive|invasive)|"
                  r"\broot system which is safe for planting near", allsent)
        if s:
            self.set("invasive_roots", "Low", Evidence(src_of(s), "stated", _short(s)))
        else:
            s = _find(r"(?:aggressive|invasive) roots?|\broots?\b[^.]{0,40}(?:damage|crack(?!s between)|lift)|"
                      r"root[- ]?system (?:is (?:very |extremely |highly )?|can become |may become )(?:aggressive|invasive)|"
                      r"(?:not|never) plant(?=[^.]*\broots?\b)[^.]{0,40}(?:near|close to)[^.]{0,30}(?:wall|paving|pool|house|building|foundation|pipe)",
                      # a negated statement is never evidence of aggressive roots
                      [x for x in allsent if not re.search(r"\b(?:not|no|non|never)\b[^.]{0,25}(?:aggressive|invasive)", x, re.I)])
            if s:
                self.set("invasive_roots", "High", Evidence(src_of(s), "stated", _short(s)))
            elif "Aggressive root system" in self.rh.get("tags", []):
                self.set("invasive_roots", "High", self.rh_ev("Tag: Aggressive root system"))
            else:
                self.set("invasive_roots", U)
        # Maintenance
        s = _find(r"low[- ]maintenance|little (?:care|maintenance)|no maintenance|thrives? on neglect|"
                  r"tolerates? (?:drought and )?neglect|easy to maintain|easy[- ]care",
                  [x for x in allsent if not re.search(r"\bcompanions?\b", x, re.I)])
        if s:
            self.set("maintenance", "Low", Evidence(src_of(s), "derived", _short(s)),
                     note=f"Maintenance derived: “{_short(s, 90)}”.")
            return
        allsent = [x for x in allsent if not re.search(r"\bconsulted\b|\bbraced\b|\bto facilitate transplanting\b", x, re.I)]  # one historic tree
        often = re.compile(r"regular|after flowering|annual|every|severe|hard\b", re.I)
        s = _find(r"(?:prune|cut back|deadhead)\w*|\btrim(?:s|med|ming)?\b", allsent)
        if not (s and often.search(s)):
            s = _find(r"\bregular pruning\b", allsent)
        if s:
            self.set("maintenance", "Medium", Evidence(src_of(s), "derived", _short(s)),
                     note=f"Maintenance derived: “{_short(s, 90)}”.")
            return
        self.set("maintenance", U)

    def _nursery(self):
        if not self.rh:
            self.set("nursery", U)
            return
        s = _find(r"popular (?:garden|landscap)|widely (?:grown|cultivated|planted|available)|"
                  r"readily available|commonly (?:grown|cultivated|planted|available)|"
                  r"available (?:at|from) (?:most|many) nurseries", self.pza_sent + self.rh_sent)
        ev = [self.rh_ev("Listed in Random Harvest catalogue: " + self.rh.get("url", ""), "stated")]
        if s:
            ev.append(Evidence("pza" if s in self.pza_sent else "rh", "stated", _short(s)))
            self.set("nursery", "Common", *ev)
        else:
            self.set("nursery", "Specialist", *ev)

    def _conservation(self):
        if self.rl.get("status"):
            note = ""
            if self.rl.get("infraspecific"):
                note = ("Conservation: assessed only below species level; all listed taxa "
                        f"share this status ({len(self.rl['infraspecific'])} taxa).")
            elif re.search(r"\b(?:subsp|var)\.", self.rl.get("taxon", "")):
                note = f"Conservation: Red List status is for {self.rl['taxon'].rstrip('.')}."
            elif "genus listing" in self.rl.get("status_basis", ""):
                note = "Conservation: status read from the Red List genus listing."
            if "genus listing" in self.rl.get("status_basis", ""):
                quote = "Genus listing: " + "; ".join(
                    self.rl.get("infraspecific") or [f"{self.rl['taxon']}: {self.rl['status']}"])
            else:
                quote = "Status and Criteria: " + self.rl["status"]
                if self.rl.get("assessment_date"):
                    note = (note + " " if note else "") + \
                        f"Red List assessment date {self.rl['assessment_date']}."
            self.set("conservation", self.rl["status"], Evidence("redlist", "stated", quote),
                     note=note)
            return
        if self.rl.get("infraspecific"):
            self.notes.append("Conservation: Red List subspecies differ – " +
                              "; ".join(self.rl["infraspecific"]) + ".")
        cons = self.pza.get("sections", {}).get("conservation", "")
        for cat in schema.LOOKUPS["conservation"]:
            if cat != U and re.search(r"\b" + re.escape(cat) + r"\b", cons):
                self.set("conservation", cat, self.pza_ev(cons))
                return
        self.set("conservation", U)


ZONE4 = "Zone 4"
HIGHVELD_PLACE = re.compile(r"\b(?:high ?veld|gauteng|johannesburg|jo'?burg|pretoria)\b", re.I)
GROWS_WELL = re.compile(r"\b(?:grows? well|does well|thrives?|performs? well|well[- ]suited|"
                        r"suitable for|successfully grown|grown successfully|"
                        r"hardy (?:in|on)|ideal for|grows? best|proven to be|"
                        r"in cultivation|commonly found|gardens they flower|mainly grows|"
                        r"seen on|occurs in gardens|is common in|able to grow in|can grow up to|should be planted in)\b", re.I)
NOT_WELL = re.compile(r"\b(?:not|never|cannot|can't|struggles?|poorly|unsuitable)\b", re.I)


def _inclusion_method(self):
    """Scope rule S05/S06: does the plant grow well in Johannesburg?
    1. SANBI Red List distribution includes Gauteng (native), else
    2. a source sentence says it grows well on the Highveld / in Gauteng, else
    3. PlantZAfrica lists it for horticultural Zone 4 (Highveld, frost).
    Otherwise it does not qualify (an owner exception can still keep it)."""
    rl_prov = self.rl.get("provinces", "")
    if rl_prov and "gauteng" in rl_prov.lower():
        self.inclusion = {"qualifies": True, "basis": "native",
                          "evidence": [Evidence("redlist", "stated",
                                                "Provincial distribution: " + rl_prov)]}
        return
    for src, sents in (("pza", self.pza_sent), ("rh", self.rh_sent)):
        for snt in sents:
            if (HIGHVELD_PLACE.search(snt) and GROWS_WELL.search(snt)
                    and not NOT_WELL.search(snt) and not CITATION.search(snt)):
                self.inclusion = {"qualifies": True, "basis": "sentence",
                                  "evidence": [Evidence(src, "stated", _short(snt))]}
                return
    zone = next((z for z in self.pza.get("zones", []) if z.startswith(ZONE4 + " ")), None)
    if zone:
        self.inclusion = {"qualifies": True, "basis": "zone4",
                          "evidence": [Evidence("pza", "stated", "Horticultural zones: " + zone)]}
        return
    # Decision S08: no Highveld evidence -> kept, marked "not yet proven"
    self.inclusion = {"qualifies": True, "basis": "unproven", "evidence": []}


UNPROVEN_PREFIX = "Highveld suitability: NOT YET PROVEN"


def unproven_note(b, fields) -> str:
    """Decision S08: say plainly that suitability is unproven and list the
    information that is available."""
    info = []
    prov = b.rl.get("provinces", "")
    if prov:
        info.append(f"Red List distribution: {prov} (Gauteng not included)")
    elif b.rl:
        info.append("Red List gives no province list (assessed below species level)")
    else:
        info.append("not found on the SANBI Red List")
    zones = b.pza.get("zones", []) if b.pza else None
    if b.pza and zones:
        info.append("PlantZAfrica zones: " + ", ".join(z.split()[0] + " " + z.split()[1] for z in zones)
                    + " (not Zone 4, Highveld)")
    elif b.pza:
        info.append("PlantZAfrica page lists no horticultural zones")
    else:
        info.append("no PlantZAfrica page")
    if "Gauteng" in str(fields["provinces"].value) and "gauteng" not in prov.lower():
        others = sorted({e.src.upper() for e in fields["provinces"].evidence if e.src != "redlist"})
        info.append("Gauteng is listed in its distribution by " + ("/".join(others) or "other sources")
                    + " (not confirmed by the Red List)")
    arts = sorted({a["site"] for a in _small_garden_table()
                   for n in a["trees"] if n in [b.name, *b.synonyms]})
    if arts:
        info.append("recommended for small gardens by " + ", ".join(arts))
    return (f"{UNPROVEN_PREFIX} – kept at the owner's request; the SANBI Red List does not "
            "confirm it as native to Gauteng and no source checked says it does well on the "
            "Highveld. Available information: "
            + "; ".join(info) + ". " + gauteng_nursery_text(fields["nursery"].value))


def gauteng_nursery_text(nursery_value: str) -> str:
    """Decision S07: for plants without explicit Gauteng information, say
    whether a Gauteng nursery sells them."""
    if nursery_value in ("Common", "Specialist"):
        return "Sold in Gauteng: listed in Random Harvest's catalogue (Gauteng indigenous nursery)."
    return "Not found in the Gauteng nursery catalogue checked (Random Harvest)."


def _first_sentence(text: str) -> str:
    """Witkoppen field values run into image captions; keep the first sentence."""
    text = re.sub(r"\s+([.,])", r"\1", (text or "").strip())
    m = re.match(r"(.+?\.)(?:\s|$)", text)
    return (m.group(1) if m else text).strip()


_SMALL_GARDEN = None


def _small_garden_table() -> list:
    global _SMALL_GARDEN
    if _SMALL_GARDEN is None:
        import yaml
        path = Path(__file__).resolve().parents[1] / "data" / "reference" / "small_garden_trees.yaml"
        _SMALL_GARDEN = (yaml.safe_load(path.read_text()) or {}).get("articles", []) if path.exists() else []
    return _SMALL_GARDEN


_POISON_TABLE = None


def _poison_table() -> dict:
    global _POISON_TABLE
    if _POISON_TABLE is None:
        import yaml
        path = Path(__file__).resolve().parents[1] / "data" / "reference" / "poison_warnings.yaml"
        _POISON_TABLE = yaml.safe_load(path.read_text())["plants"] if path.exists() else {}
    return _POISON_TABLE


_PET_TABLE = None


def _pet_table() -> dict:
    global _PET_TABLE
    if _PET_TABLE is None:
        import yaml
        path = Path(__file__).resolve().parents[1] / "data" / "reference" / "botha_penrith_2009.yaml"
        _PET_TABLE = yaml.safe_load(path.read_text()) if path.exists() else {"genera": {}}
    return _PET_TABLE


# The nursery's spelling of these names; used to find its page, not a synonym.
RH_SPELLING = {'Babiana hypogea', 'Delosperma lydenbergense',
               'Eucomis vandermerwii', 'Fingerhutia africana', 'Othonna triplinerva', 'Arctotis arctoides',
               'Jamesbritteania aurantiaca',
               'Impatiens hochstetterii',
               'Malephora purpureo crocea',
               'Salvia africana caerulea',
               'Combretum mossambicensis',
               'Senecio barbetonicus',
               'Sparmannia africana',
               'Eucomis zambeziaca',
               'Sarcocaulon vanderitae'}
COLOUR_FORMS = (" Blue", " White", " Yellow", " Pink", " Red", " Orange", " Purple",
                " Mauve", " Cream", " Lilac", " Apricot")

KEY_FIELDS = ["frost", "sun", "water", "drought", "height_max", "plant_type"]

# Owner decision (review question 3): every frost-tender plant is flagged,
# first in Notes, so it stands out when planning a Joburg garden.
NOT_GARDEN_USE = {
    "Groundcover": re.compile(r"\blegumes\b|\bstoloniferous ground cover\b", re.I),
    "Container": re.compile(r"\b(?:seeds?|seedlings?|cuttings?|germinat\w*|transplant\w*|sown?|sowing|rooted|root[- ]?bound\w*|pot[- ]?bound|(?:larger|bigger|kitchen) containers|\bbranch from the mother plant\b|pot(?:ted)? (?:them )?up)\b", re.I),
    "Border": re.compile(r"\bborders? (?:with|between|of(?! (?:the )?(?:\w+ )?(?:gardens?|beds?|lawns?|paths?))|into|to the)\b|\bborders? (?:on|of) (?:Lesotho|Swaziland|Mozambique|the)\b|"
                         r"\b(?:Lesotho|Swaziland|eSwatini|Mozambi\w+|Zimbabwe\w*|Botswana|Namibia\w*|Cape|Natal|Africa\w*|"
                         r"provinc\w+|international|country's)\b[^.,;]{0,20}\bborders?\b|\bnorthern border|\beastern border", re.I)}
# "grown from seed ... and does well in containers" does recommend it for pots
GOOD_IN_POT = re.compile(r"\b(?:do(?:es)? well|good|ideal|excellent|suit\w*|perfect|lovely|beautiful|attractive|great)\b[^.]{0,40}"
                         r"\b(?:containers?|pots?|tubs?)\b|\b(?:container|pot) (?:plant|subject|specimen)s?\b", re.I)
FROST_TENDER_FLAG = "Frost-tender: needs a sheltered spot or winter protection in Joburg."


def build_record(facts: dict, batch_entry: dict) -> dict:
    b = Builder(facts, batch_entry)
    fields = b.build()
    urls = [s["url"] for s in (b.rh, b.pza, b.rl, b.wk) if s and s.get("url")]
    urls += [t["url"] for t in b.rl.get("taxa_pages") or []]
    # Tree SA is cited only where it supplied a value (it often has no data
    # for the gap columns)
    if b.ts.get("url") and any(e.src == "treesa" for f in fields.values() for e in f.evidence):
        urls.append(b.ts["url"])
    urls += [u for u in b.extra_urls if u not in urls]
    notes = [n if n.rstrip().endswith((".", "”", "”.", ")")) else n.rstrip() + "."
             for n in [f.note for f in fields.values() if f.note] + b.notes]
    if fields["frost"].value == "Tender":
        notes.insert(0, FROST_TENDER_FLAG)
    inc = b.inclusion
    pos = 1 if notes and notes[0] == FROST_TENDER_FLAG else 0
    if inc["basis"] == "sentence":
        e = inc["evidence"][0]
        notes.insert(pos, f"Highveld suitability ({e.src.upper()}): “{e.quote}”.")
    elif inc["basis"] == "zone4":
        why = ("not native to Gauteng per the Red List" if b.rl.get("provinces") and not b._taxa_gap()
               else "Red List distribution not available")
        notes.insert(pos, f"Highveld suitability: {why}, and no source checked says how it "
                          "performs in Gauteng; PlantZAfrica lists it for Zone 4 (summer "
                          "rainfall Karoo and Highveld, frost in winter). "
                          + gauteng_nursery_text(fields["nursery"].value))
    elif inc["basis"] == "unproven":
        notes.insert(pos, unproven_note(b, fields))
    derived = sorted(k for k, f in fields.items()
                     if any(e.basis == "derived" for e in f.evidence))
    conflicts = [n for n in notes if "sources differ" in n or "contradicts itself" in n]
    unknown_key = [k for k in KEY_FIELDS if fields[k].value == U]
    n_sources = len(urls)
    if len(unknown_key) >= 2 or n_sources <= 1:
        conf = "Low"
    elif derived or conflicts:
        conf = "Medium"
    else:
        conf = "High"
    return {
        "botanical_name": b.name,
        "values": {k: f.value for k, f in fields.items()},
        "evidence": {k: [e.__dict__ for e in f.evidence] for k, f in fields.items() if f.evidence},
        "derived_fields": derived,
        "notes": notes,
        "source_urls": urls,
        "confidence": conf,
        "inclusion": {"qualifies": inc["qualifies"], "basis": inc["basis"],
                      "evidence": [e.__dict__ for e in inc["evidence"]]},
    }


Builder._inclusion = _inclusion_method
