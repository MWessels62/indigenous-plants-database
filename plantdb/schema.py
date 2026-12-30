"""Single source of truth for the database structure.

Everything that defines the Sheet lives here: column order, headers,
allowed dropdown values (Lookups), and the Data Dictionary text.
The sheet-setup payload, the validators and the row builder all read
from this module, so a change made here flows everywhere.
"""

from __future__ import annotations

from dataclasses import dataclass, field

UNKNOWN = "Unknown"
NA = "N/A"
MULTI_SEP = ", "  # Google Sheets multi-select chips store values as "A, B"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# ---------------------------------------------------------------------------
# Lookups: the allowed values for every controlled-vocabulary column.
# "Unknown" is always allowed so that unverifiable values are explicit.
# ---------------------------------------------------------------------------
LOOKUPS: dict[str, list[str]] = {
    "plant_type": ["Tree", "Shrub", "Groundcover", "Grass", "Bulb",
                   "Succulent", "Climber", "Perennial", UNKNOWN],
    "leaf_habit": ["Evergreen", "Deciduous", "Semi-deciduous", UNKNOWN],
    "province": ["Gauteng", "Limpopo", "Mpumalanga", "North West",
                 "Free State", "KwaZulu-Natal", "Eastern Cape",
                 "Western Cape", "Northern Cape", UNKNOWN],
    "biome": ["Grassland", "Savanna", "Forest", "Fynbos", "Succulent Karoo",
              "Nama-Karoo", "Albany Thicket", "Indian Ocean Coastal Belt",
              "Desert", "Azonal (wetland/riverine)", UNKNOWN],
    "yes_no": ["Y", "N", UNKNOWN],
    "sun": ["Full sun", "Partial shade", "Shade", UNKNOWN],
    "frost": ["Hardy", "Moderate", "Tender", UNKNOWN],
    "low_med_high": ["Low", "Medium", "High", UNKNOWN],
    "high_med_low": ["High", "Medium", "Low", UNKNOWN],
    "soil": ["Well-drained", "Sandy", "Loamy", "Clay", "Rocky", "Moist",
             "Wet / marshy", "Adaptable", UNKNOWN],
    "shape": ["Upright", "Rounded", "Spreading", "Weeping", "Clumping",
              "Mat-forming", "Climbing", UNKNOWN],
    "growth_rate": ["Fast", "Medium", "Slow", UNKNOWN],
    "hedge": ["Good", "Fair", "Poor", UNKNOWN],
    "hedge_type": ["Formal", "Informal", "Screen", NA, UNKNOWN],
    "garden_use": ["Border", "Groundcover", "Screen", "Feature", "Container",
                   "Rockery", "Pond edge", UNKNOWN],
    "flower_colour": ["White", "Cream", "Yellow", "Orange", "Red", "Pink",
                      "Purple", "Blue", "Green", "Brown", "Inconspicuous",
                      UNKNOWN],
    "month": MONTHS + [UNKNOWN],
    "birds": ["Nectar", "Fruit", "Seed", "Insects", "Nesting", "None", UNKNOWN],
    "pet_toxicity": ["Toxic", "Mildly toxic", "Poisonous – dogs not confirmed",
                     "Non-toxic", UNKNOWN],
    "nursery": ["Common", "Specialist", "Rare", UNKNOWN],
    "conservation": ["Least Concern", "Near Threatened", "Vulnerable",
                     "Endangered", "Critically Endangered",
                     "Extinct in the Wild", "Extinct", "Critically Rare",
                     "Rare", "Declining", "Data Deficient (DDD)",
                     "Data Deficient (DDT)", "Not Evaluated", UNKNOWN],
    "confidence": ["High", "Medium", "Low"],
}


@dataclass(frozen=True)
class Column:
    key: str                 # field name used in data/plants/*.yaml
    header: str              # header shown in the Sheet
    group: str               # Identity, Climate & site, ...
    kind: str                # text | single | multi | number | date | id
    definition: str
    lookup: str | None = None
    units: str = ""
    rule: str = ""           # how the value is sourced / derived
    required: bool = False   # must be non-empty (may still be "Unknown")
    width: int = 140         # column width in pixels for the Sheet


COLUMNS: list[Column] = [
    # Identity -------------------------------------------------------------
    Column("id", "ID", "Identity", "id",
           "Stable row identifier, assigned on first insert and never reused.",
           units="P0001 format", rule="Assigned by the script.",
           required=True, width=70),
    Column("botanical_name", "Botanical name", "Identity", "text",
           "Currently accepted scientific name (genus + species, plus "
           "subspecies/variety where relevant). Upsert key: one row per name.",
           rule="As used by SANBI where available; otherwise the name used by "
                "the nursery source, with the accepted-name check noted.",
           required=True, width=200),
    Column("synonyms", "Synonyms", "Identity", "text",
           "Other scientific names the plant is sold or published under "
           "(e.g. old Acacia names). Used to catch duplicates.",
           units="Semicolon-separated", rule="Copied from sources.", width=180),
    Column("family", "Family", "Identity", "text",
           "Botanical family.", rule="Copied from sources.",
           required=True, width=130),
    Column("common_en", "Common name (English)", "Identity", "text",
           "English common name(s).", units="Semicolon-separated",
           rule="Copied from sources.", width=180),
    Column("common_af", "Common name (Afrikaans)", "Identity", "text",
           "Afrikaans common name(s).", units="Semicolon-separated",
           rule="Copied from sources.", width=180),
    Column("common_other", "Common name (Zulu / other)", "Identity", "text",
           "isiZulu and other South African language names, with the "
           "language in brackets.", units="e.g. umtholo (Zulu); Morutlhare (Tswana)",
           rule="Copied from sources.", width=220),
    Column("plant_type", "Plant type", "Identity", "multi",
           "Growth form. Up to two values where a plant genuinely fits both "
           "(e.g. 'Shrub, Succulent').", lookup="plant_type",
           rule="Mapped from nursery category (e.g. 'Tree - Small' = Tree; "
                "'Groundcovers and Perennials' resolved from the description).",
           required=True, width=150),
    Column("leaf_habit", "Evergreen / Deciduous", "Identity", "single",
           "Leaf retention in Johannesburg conditions. For bulbs and "
           "perennials that die back, 'Deciduous' means dormant part of the year.",
           lookup="leaf_habit",
           rule="Random Harvest (Gauteng-based) value preferred. "
                "'Variably deciduous' = Semi-deciduous.",
           required=True, width=150),
    # Climate & site -------------------------------------------------------
    Column("provinces", "Native provinces", "Climate & site", "multi",
           "South African provinces where the plant occurs naturally.",
           lookup="province",
           rule="SANBI Red List provincial distribution when available; "
                "provinces only other sources list are given in Notes, not "
                "added. Otherwise the union of PlantZAfrica and Random Harvest.",
           required=True, width=220),
    Column("biomes", "Native biomes", "Climate & site", "multi",
           "Biome(s) of its natural habitat (SANBI biome classification).",
           lookup="biome",
           rule="Only filled when a source names the biome or a habitat that "
                "maps to one unambiguously; otherwise Unknown.",
           required=True, width=180),
    Column("highveld_native", "Highveld native", "Climate & site", "single",
           "Occurs naturally on the Highveld. Uses 'native to Gauteng' as the "
           "proxy, because Joburg sits on the Highveld.",
           lookup="yes_no",
           rule="Y if Gauteng is in the native provinces, or Random Harvest "
                "tags it 'Local to Gauteng' and the Red List does not exclude "
                "Gauteng. N if the distribution excludes Gauteng (conflicts "
                "noted). Otherwise Unknown.",
           required=True, width=120),
    Column("sun", "Sun", "Climate & site", "multi",
           "Light conditions it grows well in.", lookup="sun",
           rule="'Sun - Full'/'Sun - Morning'/'Sun - Afternoon' = Full sun; "
                "'Semi-shade'/'Shade - Light' = Partial shade; "
                "'Shade'/'Shade - Deep' = Shade.",
           required=True, width=180),
    Column("frost", "Frost tolerance", "Climate & site", "single",
           "Tolerance of Johannesburg winter frost. Hardy = survives regular "
           "hard frost unprotected; Moderate = light frost or needs protection "
           "when young; Tender = damaged by frost.", lookup="frost",
           rule="'Frost Hardy'/'Very hardy' = Hardy; 'Fairly Hardy'/'Protect "
                "when young' = Moderate; 'Susceptible to Frost'/'Delicate' = "
                "Tender. Conflicts: lower rating wins. Tender plants get "
                "a frost-protection flag at the start of Notes.",
           required=True, width=120),
    Column("water", "Water needs", "Climate & site", "single",
           "Water needed once established.", lookup="low_med_high",
           rule="From explicit statements (e.g. 'water-wise', 'needs regular "
                "watering', 'grows in damp areas'). Derived values noted.",
           required=True, width=110),
    Column("drought", "Drought tolerance", "Climate & site", "single",
           "Ability to survive dry periods once established.",
           lookup="high_med_low",
           rule="'Drought Resistant' = High; 'Drought Hardy' = Medium "
                "(conservative: RH does not define its scale); 'Needs "
                "Watering' = Low. Conflicts: lower rating wins.",
           required=True, width=120),
    Column("soil", "Soil preference", "Climate & site", "multi",
           "Soil types it does well in.", lookup="soil",
           rule="Mapped from nursery soil tags and source text.",
           required=True, width=170),
    # Size & form ----------------------------------------------------------
    Column("height_min", "Height min (m)", "Size & form", "number",
           "Lower end of mature height given by the sources.", units="metres",
           rule="Copied from sources; widest range across sources, conflicts "
                "noted. Single figure 'up to X' = min Unknown. Sizes of "
                "flowers, leaves, fruit or bulbs are ignored. A garden or "
                "Highveld height goes in Garden height max.",
           required=True, width=95),
    Column("height_max", "Height max (m)", "Size & form", "number",
           "Upper end of mature height given by the sources. Can be the size "
           "in the wild; see Garden height max.", units="metres",
           rule="Copied from sources.", required=True, width=95),
    Column("garden_height_max", "Garden height max (m)", "Size & form", "number",
           "Maximum height in gardens or on the Highveld, where a source gives "
           "one. Often smaller than Height max.", units="metres",
           rule="Only from a source sentence about gardens, cultivation or the "
                "Highveld, using the figure in that part of the sentence. "
                "Unknown otherwise.", required=True, width=105),
    Column("spread_min", "Spread min (m)", "Size & form", "number",
           "Lower end of typical mature spread.", units="metres",
           rule="Copied from sources (whole-plant spread only), including "
                "Witkoppen's 'Size: ... by X m'; widest range across sources.",
           required=True, width=95),
    Column("spread_max", "Spread max (m)", "Size & form", "number",
           "Upper end of typical mature spread.", units="metres",
           rule="Copied from sources.", required=True, width=95),
    Column("shape", "Shape / form", "Size & form", "single",
           "Overall growth habit.", lookup="shape",
           rule="From source descriptions.", required=True, width=120),
    Column("growth_rate", "Growth rate", "Size & form", "single",
           "Speed of growth in garden conditions.", lookup="growth_rate",
           rule="'Fast Growing' = Fast; 'Moderate' = Medium; "
                "'Slow Growing' = Slow.", required=True, width=110),
    Column("hedge", "Hedge suitability", "Size & form", "single",
           "How well it works as a hedge.", lookup="hedge",
           rule="Good if a source recommends it for hedging/clipping; "
                "Poor only if a source says it is unsuitable; otherwise Unknown.",
           required=True, width=120),
    Column("hedge_type", "Hedge type", "Size & form", "multi",
           "Formal = clipped hedge; Informal = unclipped hedge; Screen = "
           "visual screen. N/A when hedge suitability is Poor.",
           lookup="hedge_type",
           rule="'Hedge - clipped' = Formal; 'Hedge' = Informal; "
                "'Screen plant' = Screen.", required=True, width=140),
    Column("garden_uses", "Garden uses", "Size & form", "multi",
           "Roles it suits in a garden.", lookup="garden_use",
           rule="'Specimen'/'Form Plant' = Feature; 'Rockeries and retaining "
                "walls' = Rockery; 'Container Plant' = Container; 'Screen "
                "plant'/'Hedge' = Screen; 'Damp areas'/water-side = Pond edge.",
           required=True, width=220),
    # Flowers --------------------------------------------------------------
    Column("flower_colour", "Flower colour", "Flowers", "multi",
           "Main flower colour(s).", lookup="flower_colour",
           rule="From source text, else nursery colour tag ('White - Cream' "
                "resolved from the description).", required=True, width=150),
    Column("flowering_months", "Flowering months", "Flowers", "multi",
           "Months it normally flowers in South Africa.", lookup="month",
           units="3-letter months, calendar order",
           rule="Random Harvest flowering calendar, else source text.",
           required=True, width=200),
    Column("flowering_count", "Flowering months (count)", "Flowers", "number",
           "Number of months a year it flowers (1–12).", units="count of months",
           rule="Calculated by the script from Flowering months; Unknown when "
                "the months are Unknown.",
           required=True, width=110),
    # Wildlife -------------------------------------------------------------
    Column("pollinators", "Pollinators", "Wildlife", "single",
           "Attracts bees, butterflies or other pollinating insects.",
           lookup="yes_no",
           rule="Y if a source says the flowers attract or are visited by "
                "bees, butterflies or other insects. Being a caterpillar "
                "host plant or wind-pollinated does not count.",
           required=True, width=100),
    Column("butterfly_host", "Butterfly host plant", "Wildlife", "single",
           "Caterpillars of at least one butterfly/moth species feed on it.",
           lookup="yes_no",
           rule="Y if a source names it as a larval host plant.",
           required=True, width=120),
    Column("butterfly_species", "Butterfly species", "Wildlife", "text",
           "Butterfly species that use it as a host, where named.",
           units="Semicolon-separated", rule="Copied from sources.",
           width=200),
    Column("birds", "Birds", "Wildlife", "multi",
           "What it offers birds.", lookup="birds",
           rule="From explicit source statements (nectar, fruit, seed, "
                "nesting). 'Bird Friendly' tag alone is not enough. 'Insects' = "
                "a source says the plant attracts insects (food for "
                "insect-eating birds); this is derived, so noted.",
           required=True, width=150),
    # Practical & safety ---------------------------------------------------
    Column("pet_toxicity", "Pet toxicity (dogs)", "Practical & safety",
           "single",
           "Screening only, not veterinary advice. Filled when a source "
           "explicitly states toxicity (or safety) for dogs, or the plant's "
           "genus is named in Botha & Penrith (2009).",
           lookup="pet_toxicity",
           rule="Explicit dog/pet statements only, except (decision Q03) a genus "
                "named in Botha & Penrith (2009), once its passage is reviewed: "
                "Toxic if it describes deaths or severe poisoning in dogs or "
                "cats (Q04), else Mildly toxic; derived and noted. 'Poisonous – "
                "dogs not confirmed' (W37) = a source gives a poison warning "
                "(people, livestock or in general) but does not mention dogs; "
                "the warning is quoted in Notes. Otherwise Unknown, which does "
                "not mean safe.",
           required=True, width=130),
    Column("thorns", "Thorns / spines", "Practical & safety", "single",
           "Has thorns, spines or prickles.", lookup="yes_no",
           rule="Y if a source describes thorns/spines/prickles; N if a "
                "source says 'No thorns'. Negated sentences and names such as "
                "'hook-thorn' are not evidence. Sources disagree: Y kept.",
           required=True, width=110),
    Column("invasive_roots", "Invasive roots risk", "Practical & safety",
           "single",
           "Risk of roots damaging walls, paving, pools or pipes.",
           lookup="low_med_high",
           rule="From explicit source statements about the root system; "
                "'not aggressive' = Low, 'aggressive' = High (negations are "
                "never read as aggressive). Sources disagree: higher risk kept.",
           required=True, width=130),
    Column("maintenance", "Maintenance level", "Practical & safety", "single",
           "Ongoing care needed (pruning, deadheading, watering, tidying).",
           lookup="low_med_high",
           rule="From explicit statements (e.g. 'low maintenance', 'prune "
                "after flowering'). Derived values noted. Sources disagree: "
                "higher maintenance kept.",
           required=True, width=120),
    Column("nursery", "Nursery availability (Gauteng)", "Practical & safety",
           "single",
           "How easy it is to buy in Gauteng.", lookup="nursery",
           rule="See Data Dictionary note on nursery availability.",
           required=True, width=150),
    Column("conservation", "Conservation status (SANBI)",
           "Practical & safety", "single",
           "Category on the SANBI Red List of South African Plants.",
           lookup="conservation",
           rule="SANBI Red List only. If assessed only below species level, "
                "used only when every subspecies/variety has the same status "
                "(noted). Assessment date in Notes.",
           required=True, width=170),
    # Meta -----------------------------------------------------------------
    Column("notes", "Notes", "Meta", "text",
           "Joburg growing notes, flags (e.g. needs frost protection), "
           "source conflicts, and which values were derived.", width=320),
    Column("source_urls", "Source URL(s)", "Meta", "text",
           "Every page used for this row.", units="One URL per line",
           required=True, width=260),
    Column("confidence", "Data confidence", "Meta", "single",
           "High = key values stated directly by a cited source, no "
           "unresolved conflicts. Medium = some values derived from source "
           "wording, or conflicts resolved conservatively. Low = key values "
           "missing or from a single secondary source.",
           lookup="confidence", required=True, width=110),
    Column("last_updated", "Last updated", "Meta", "date",
           "Date the row was last written by the script.", units="YYYY-MM-DD",
           required=True, width=110),
]

COLUMN_BY_KEY = {c.key: c for c in COLUMNS}
HEADERS = [c.header for c in COLUMNS]
NUMERIC_PAIRS = [("height_min", "height_max"), ("spread_min", "spread_max")]

# Extra Data Dictionary notes that don't fit in one column definition.
DICTIONARY_NOTES = [
    ("Unknown", "Entered whenever a value cannot be found in, or derived "
                "from a specific statement in, a cited source. Never guessed."),
    ("Derived values", "A value worked out from a specific source sentence "
                       "rather than stated outright. The Notes column says "
                       "what was derived from what, and the row's confidence "
                       "is at most Medium."),
    ("Conflicts", "Where sources disagree, the more conservative value is "
                  "used (e.g. lower frost tolerance) and the conflict is "
                  "recorded in Notes. A source that contradicts itself on a "
                  "field (e.g. two different drought tags) is set aside for "
                  "that field and the other sources decide; if no other "
                  "source has a value, its most conservative value is used. "
                  "Either way the row is noted and is at most Medium "
                  "confidence."),
    ("Inclusion rule", "A plant is included if the SANBI Red List says it is "
                       "native to Gauteng, or a source says it grows well on the "
                       "Highveld or in Gauteng gardens, or PlantZAfrica lists it "
                       "for horticultural Zone 4 (Highveld, frost in winter). Non-"
                       "natives get a 'Highveld suitability' line in Notes. Any "
                       "plant without explicit Gauteng information also gets a "
                       "line saying whether a Gauteng nursery (Random Harvest) "
                       "sells it. A plant that meets none of these is still "
                       "kept: its Notes start 'Highveld suitability: NOT YET "
                       "PROVEN' and list the information available (or the "
                       "owner's experience). See the Assumptions & Decisions "
                       "tab (S05–S08)."),
    ("Multi-select", "Multi-select cells hold values separated by a comma "
                     "and a space, e.g. 'Full sun, Partial shade'."),
    ("Nursery availability", "Common = listed by Random Harvest AND described "
                             "by a source as popular, widely grown or readily "
                             "available; Specialist = listed by Random Harvest "
                             "(indigenous specialist nursery) only; Unknown = "
                             "not found in the listings checked (absence is "
                             "not proof of rarity). Rare is used only when a "
                             "source says the plant is hard to obtain."),
    ("Pet toxicity", "Screening aid only, not veterinary advice. Absence "
                     "of a toxicity record does not mean a plant is safe."),
]
