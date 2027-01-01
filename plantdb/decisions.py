"""Assumptions & Decisions log: every judgement call the data depends on.

Each entry says what was decided, why, what it does to the data, who
decided it, and whether the owner has reviewed it. The Sheet's
"Assumptions & Decisions" tab is written from this list, so edit here and
re-run `python -m plantdb decisions` to get the values to write.

Decided by:  Owner – brief / Owner – setup / Owner – review / Owner – request
             (the project owner chose it) or Claude – proposed (a working
             assumption Claude made that the owner has not yet reviewed).
Status:      Agreed / In use – not reviewed / Open question.
Examples and counts refer to the 20-plant trial batch (2026-12-18).
"""

from __future__ import annotations

from dataclasses import dataclass

DECIDED_BY = ["Owner – brief", "Owner – setup", "Owner – review",
              "Owner – request", "Claude – proposed"]
STATUS = ["Agreed", "In use – not reviewed", "Open question"]
HEADERS = ["ID", "Area", "Decision or assumption", "Why",
           "Effect on the data (example)", "Columns affected", "Decided by",
           "Status", "Date agreed / last changed"]
WIDTHS = [60, 110, 380, 280, 360, 170, 140, 150, 110]


@dataclass(frozen=True)
class Decision:
    id: str
    area: str
    decision: str
    why: str
    effect: str
    columns: str
    decided_by: str
    status: str
    date: str


DECISIONS: list[Decision] = [
    # Scope ------------------------------------------------------------------
    Decision("S01", "Scope",
             "Include South African indigenous species that grow well in "
             "Johannesburg, including Cape and KwaZulu-Natal species proven "
             "on the Highveld.",
             "Project brief.",
             "Plants are not limited to Gauteng natives: 6 of 20 trial plants "
             "are not native to Gauteng (e.g. Agapanthus praecox).",
             "All rows", "Owner – brief", "Agreed", "2026-12-17"),
    Decision("S02", "Scope",
             "Leave out species that are frost-tender AND need high summer "
             "humidity, unless widely grown in Joburg with protection (then "
             "flag in Notes).",
             "Project brief: Joburg has regular hard frost and dry winters.",
             "No trial plant was excluded under this rule. It is applied when "
             "choosing each new batch.",
             "All rows; Notes", "Owner – brief", "Agreed", "2026-12-17"),
    Decision("S03", "Scope",
             "Frost-tender plants are kept (the brief excludes them only if "
             "they also need high summer humidity). Every plant rated Tender "
             "gets a flag at the start of Notes: \"Frost-tender: needs a "
             "sheltered spot or winter protection in Joburg.\"",
             "Review question 3, answer (a): keeps common Joburg plants while "
             "making the risk visible.",
             "2 trial rows flagged: Plumbago auriculata, Plectranthus "
             "ciliatus. Applies automatically to future batches.",
             "Frost tolerance; Notes", "Owner – review", "Agreed",
             "2026-12-18"),
    Decision("S04", "Scope",
             "The 20 trial plants were hand-picked well-known Joburg garden "
             "plants, not a random sample.",
             "To test the pipeline on plants with good source coverage.",
             "Later batches with less-documented plants will probably have "
             "more Unknown values than the trial.",
             "All rows", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("S05", "Scope",
             "A species qualifies as growing well in Johannesburg if the SANBI "
             "Red List says it is native to Gauteng, or a cited source says "
             "it grows well on the Highveld or in Gauteng gardens (see S06). "
             "Plants that fail are still kept, marked 'not yet proven' (S08), "
             "or on the owner's experience (S07).",
             "Review question 4, answer (b): stricter than a nursery-listing "
             "test.",
             "Trial: 14 qualify as Gauteng natives (Red List), 5 via "
             "PlantZAfrica Zone 4, 1 owner exception. (Eucomis autumnalis moved "
             "from Zone 4 to native once its Red List species page was fetched, "
             "2026-12-28.)",
             "All rows; Notes", "Owner – review", "Agreed", "2026-12-19"),
    Decision("S06", "Scope",
             "PlantZAfrica's 'Horticultural zones' tag for Zone 4 ('Summer "
             "rainfall Karoo and Highveld, Frost in winter') counts as a source "
             "saying a plant grows on the Highveld. Such plants get a Notes "
             "line saying so, that no source says how they perform in "
             "Gauteng, and whether a Gauteng nursery sells them (S07).",
             "Review question 5, answer (b). It is SANBI's own garden-climate "
             "classification, though a tag rather than explicit Gauteng "
             "information.",
             "5 trial plants qualify this way (e.g. Aloe arborescens, "
             "Tecomaria capensis), each with a 'Highveld suitability' note.",
             "Notes", "Owner – review", "Agreed", "2026-12-24"),
    Decision("S07", "Scope",
             "Any plant without explicit information on Gauteng suitability "
             "(qualifying only via Zone 4, or kept by the owner) has a Notes "
             "line saying whether a Gauteng nursery sells it (listed in Random "
             "Harvest's catalogue, or not found). The owner can also keep a "
             "plant that fails the rule on their own experience; recorded in "
             "data/overrides/<plant>.yaml (owner_keep).",
             "Owner's instruction (review questions 5 and 6): nursery "
             "availability is the practical signal when sources are silent. "
             "The owner knows Agapanthus praecox grows well in Joburg.",
             "6 trial plants carry the nursery line (5 Zone 4 plants and "
             "Agapanthus praecox, the one owner exception); all 6 are listed "
             "by Random Harvest.",
             "Notes", "Owner – review", "Agreed", "2026-12-24"),
    Decision("S08", "Scope",
             "Plants that meet none of the inclusion routes are still kept, "
             "with a Notes line starting 'Highveld suitability: NOT YET PROVEN' "
             "that lists the information available: Red List distribution (or "
             "why there is none), PlantZAfrica zones (or no page), small-garden "
             "recommendations, and whether a Gauteng nursery sells it.",
             "Owner's instruction (2026-12-28): keep all such plants but say "
             "clearly that their suitability is unproven.",
             "Batch 2: 9 plants kept this way (e.g. Apodytes dimidiata, "
             "Dymondia margaretae, Kniphofia praecox). Filter Notes for 'NOT "
             "YET PROVEN' to find them.",
             "Notes", "Owner – request", "Agreed", "2026-12-28"),
    Decision("S09", "Scope",
             "The 'source sentence' route also accepts wording that shows a "
             "plant growing on the Highveld or in Gauteng: 'proven to be', "
             "'grows best', 'in cultivation', 'commonly found', 'seen on', "
             "'able to grow in' (added with batch 22), 'can grow up to' and "
             "'should be planted in' (added with batches 23 and 24), or "
             "flowering in Pretoria gardens. A bare distribution list naming "
             "Gauteng still does not count.",
             "The first wording list missed clear statements, e.g. Noltea: 'On "
             "the highveld, it has proven to be frost resistant'. All 9 "
             "sentences accepted were read one by one.",
             "7 Zone 4 plants now quote a Highveld sentence in Notes instead, "
             "e.g. Vachellia xanthophloea, Cussonia paniculata, Felicia "
             "amelloides. No plant was added or dropped.",
             "Notes", "Owner – review", "Agreed", "2026-12-29"),
    # Sources ----------------------------------------------------------------
    Decision("R01", "Sources",
             "Source priority: SANBI PlantZAfrica, then SANBI Red List, then "
             "Random Harvest and Witkoppen nurseries, then other reputable "
             "sources (each listed on the Sources tab).",
             "Project brief.",
             "All 20 trial rows cite Random Harvest and the Red List; 19 cite "
             "PlantZAfrica (Eragrostis curvula has no PlantZAfrica page).",
             "Source URL(s); all data columns", "Owner – brief", "Agreed",
             "2026-12-17"),
    Decision("R02", "Sources",
             "Witkoppen nursery is not used yet.",
             "Random Harvest (also Gauteng-based) covered all 20 trial "
             "plants.",
             "Nursery-based values come from Random Harvest alone. Can be "
             "added for plants Random Harvest does not list.",
             "Nursery availability; several", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("R03", "Sources",
             "Native provinces come from the SANBI Red List when it has them. "
             "Provinces that only other sources list are given in Notes, not "
             "added.",
             "The Red List is SANBI's official distribution record, and the "
             "cautious choice: wrongly calling a plant local is worse than "
             "missing one.",
             "Aloe arborescens: Red List excludes Gauteng, so Highveld native "
             "= N although PlantZAfrica and Random Harvest list Gauteng. 5 "
             "rows have extra provinces in Notes.",
             "Native provinces; Highveld native", "Owner – review", "Agreed",
             "2026-12-18"),
    Decision("R04", "Sources",
             "Conservation status comes from the SANBI Red List only. If a "
             "species is assessed only at subspecies or variety level, that "
             "status is used only when every subspecies shares it. The "
             "assessment date goes in Notes.",
             "Avoids implying a species-level assessment that does not exist.",
             "4 rows carry a subspecies or genus-listing note (e.g. "
             "Agapanthus praecox: 3 subspecies, all Least Concern).",
             "Conservation status (SANBI)", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("R05", "Sources",
             "When PlantZAfrica titles a plant's page with another name, our "
             "botanical name is kept and theirs is added as a synonym, with a "
             "Notes line. Hook-thorn: Senegalia caffra (SANBI Red List) is "
             "kept; Senegalia afra (PlantZAfrica, \"previously called Acacia "
             "caffra\") is a synonym.",
             "Review question 6, answer (a): the two SANBI sources disagree; "
             "keeping the name avoids changing the row's matching key, and the "
             "synonym means searches and future batches find either name.",
             "1 trial row: Senegalia caffra now lists 'Acacia caffra; "
             "Senegalia afra'. Applies automatically to future batches.",
             "Botanical name, Synonyms, Notes", "Owner – review", "Agreed",
             "2026-12-24"),
    Decision("R06", "Sources",
             "Witkoppen Wildflower Nursery (Johannesburg) plant posts are used "
             "for the gap columns only: spread (from 'Size: ... by X m'), "
             "thorns, invasive roots and maintenance. Its heights (including "
             "bracketed figures such as '(–17 m)') are not used, and its "
             "'Poisonous' line is quoted in Notes only. Where it disagrees with "
             "another source, the more cautious value is kept and noted.",
             "Review question 10, answer (a). Named in the brief; fills columns "
             "the other sources rarely cover. Caveat: the site's homepage "
             "carries injected betting-site text and has not been updated since "
             "about 2022; the plant posts read (2018–2021) are clean.",
             "11 of 20 trial plants have a post. Unknowns fell: spread min "
             "19→9, spread max 18→9, thorns 18→11, invasive roots 16→8, "
             "maintenance 17→8. All 53 Witkoppen quotes verified.",
             "Spread, Thorns, Invasive roots, Maintenance, Notes",
             "Owner – review", "Agreed", "2026-12-25"),
    Decision("R07", "Sources",
             "Pet toxicity source: Botha & Penrith (2009), 'Potential plant "
             "poisonings in dogs and cats in southern Africa', J. S. Afr. Vet. "
             "Assoc. 80(2): 63–74 (peer-reviewed; CC BY 4.0, read from the "
             "journal site; the University of Pretoria repository disallows "
             "automated access).",
             "Review question 10, answer (a): the only peer-reviewed southern "
             "African source on dogs and cats found.",
             "Of the 20 trial plants only Crinum is mentioned, at genus level "
             "(\"Amaryllis – amaryllis, crinum\" among garden lilies with "
             "alkaloids). Its 'dagga' (cannabis) and 'garlic' (Allium) are not "
             "wild dagga or wild garlic. No Pet toxicity value filled yet – see "
             "Q03.",
             "Pet toxicity (dogs)", "Owner – review", "Agreed", "2026-12-25"),
    Decision("R08", "Sources",
             "Tree SA (treesa.org) is used for trees: thorns and roots from the "
             "'General Info – summary' paragraph, read sentence by sentence "
             "('Stipules lack spines. It has … paired spines.' is thorny). It is "
             "cited only on rows where it supplied a value.",
             "Review question 10: add after confirming who runs it. It is a "
             "personal project by David Becking (botany-trained) since 2014, "
             "still updated (2026), thanking SANBI-linked botanists (Alice "
             "Notten, Alice Aubrey, Andrew Hankey, Robert Archer) for ID help. "
             "One person's work, not an institution's.",
             "10 of 20 trial plants have a page; 5 gave thorns (all quotes "
             "verified, no conflicts). New: Aloe arborescens thorns Y (\"Only "
             "margins have spines\"). None of the 10 summaries mentions roots or "
             "spread.",
             "Thorns, Invasive roots", "Owner – review", "Agreed", "2026-12-25"),
    Decision("R09", "Sources",
             "From batch 2, each species' Red List page is found with the Red "
             "List site's own species search (first results page): an exact "
             "species match gives its page; otherwise the genus listing is "
             "searched. Web searches are no longer needed.",
             "Cheaper and more reliable than one web search per species; same "
             "polite-fetch rules (robots.txt, 10 s between requests).",
             "Species assessed only at subspecies level (e.g. Ziziphus "
             "mucronata) get their status from the genus listing but no "
             "province list, so the 'Gauteng native' route cannot apply; they "
             "can still qualify via a Highveld sentence or Zone 4.",
             "Conservation status, Native provinces, Highveld native",
             "Owner – review", "Agreed", "2026-12-29"),
    Decision("R10", "Sources",
             "A page counts as missing only if the site says so (not found, or "
             "'not yet published'). Any refusal, outage or timeout is an error: "
             "the plant is not built until the page has been fetched. If the "
             "Red List search does not know a genus, the site's genus index is "
             "used.",
             "In batch 3 a PlantZAfrica 'not yet published' page was misread as "
             "a block, so later plants looked as if they had no page.",
             "49 of 50 batch 3 plants have a PlantZAfrica page (only Vachellia "
             "robusta is unpublished). The 7 earlier 'no page' plants were "
             "re-checked and are genuinely missing.",
             "Source URLs, all sourced columns", "Owner – review",
             "Agreed", "2026-12-29"),
    # Accuracy ---------------------------------------------------------------
    Decision("A01", "Accuracy",
             "Never invent plant data. If a value cannot be found or "
             "verified, enter Unknown and lower the confidence.",
             "Project brief: accuracy matters more than a complete-looking "
             "sheet.",
             "Several columns are mostly Unknown (Pet toxicity 20 of 20, "
             "Spread min 19, Spread max 18, Thorns 18, Maintenance 17).",
             "All data columns", "Owner – brief", "Agreed", "2026-12-17"),
    Decision("A02", "Accuracy",
             "A value may be derived (worked out rather than stated) only "
             "from a specific cited sentence. Derived values are named in "
             "Notes and cap the row at Medium confidence.",
             "Setup choice 'Option b': fills more gaps while staying "
             "traceable.",
             "17 of 20 rows have at least one derived value, e.g. Aloe "
             "arborescens maintenance Low from \"it will tolerate drought and "
             "neglect once established\".",
             "Water needs, Maintenance, Shape, Biomes, Flowering months",
             "Owner – setup", "Agreed", "2026-12-17"),
    Decision("A03", "Accuracy",
             "Pet toxicity is filled only when a source states it for dogs or "
             "pets, with one exception (Q03): a genus named in the Botha & "
             "Penrith (2009) veterinary review gives 'Mildly toxic', derived "
             "and noted. General toxicity mentions are quoted in Notes only.",
             "A wrong 'Non-toxic' could harm a pet; the owner accepted "
             "genus-level evidence from a peer-reviewed dogs-and-cats source.",
             "1 trial row filled: Crinum bulbispermum = Mildly toxic. The other "
             "19 are Unknown. Combretum erythrophyllum's \"reputed to be "
             "poisonous\" is quoted in Notes only.",
             "Pet toxicity (dogs); Notes", "Owner – review", "Agreed",
             "2026-12-25"),
    Decision("A04", "Accuracy",
             "Where sources disagree, the most conservative value is used "
             "(lower frost or drought tolerance, slower growth) and the "
             "conflict is noted.",
             "Project brief.",
             "14 rows note a disagreement between sources, e.g. Agapanthus praecox "
             "frost: Random Harvest Hardy vs PlantZAfrica Moderate, so "
             "Moderate.",
             "Frost tolerance, Drought tolerance, Growth rate",
             "Owner – brief", "Agreed", "2026-12-17"),
    Decision("A05", "Accuracy",
             "A source that contradicts itself on a field is set aside for "
             "that field and the other sources decide. If no other source has "
             "a value, its most conservative value is used.",
             "Review question 1, answer (b).",
             "Searsia lancea: Random Harvest tagged it both 'Drought Hardy' "
             "and 'Needs Watering'; PlantZAfrica's \"drought resistant\" "
             "decides, so Drought High and Water needs Low.",
             "Frost tolerance, Drought tolerance, Growth rate",
             "Owner – review", "Agreed", "2026-12-18"),
    Decision("A06", "Accuracy",
             "When sources give different heights or spreads, the widest "
             "range across sources is used (not the most conservative).",
             "A range shows what the plant can reach; picking one source "
             "would hide the other.",
             "Celtis africana height 10–30 m (Random Harvest 10–30 m, "
             "PlantZAfrica up to 25 m).",
             "Height min/max, Spread min/max", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("A07", "Accuracy",
             "Height max keeps the largest height the sources give (often the "
             "size in the wild). A separate 'Garden height max (m)' column "
             "holds the garden or Highveld height when a source states one, "
             "taken from the part of the sentence that names the garden or "
             "Highveld.",
             "Review question 7, answer (b): keeps both figures; Phase 2 can "
             "use the garden figure where there is one.",
             "2 trial plants have a garden figure: Celtis africana 30 m → 12 m "
             "in gardens; Buddleja saligna 10 m → 5 m on the Highveld. The "
             "other 18 are Unknown.",
             "Height max, Garden height max", "Owner – review", "Agreed",
             "2026-12-24"),
    Decision("A08", "Accuracy",
             "Data confidence: Low = 2 or more key fields (frost, sun, water, "
             "drought, height max, plant type) Unknown, or only 1 source. "
             "Medium = any derived value or any conflict (size ranges "
             "included). High = everything else.",
             "A simple, repeatable rating built from the brief's rules.",
             "Trial: 0 High, 19 Medium, 1 Low (Themeda triandra). Almost "
             "every plant has a derived value or a conflict, so High is rare "
             "under this rule.",
             "Data confidence", "Owner – review", "Agreed",
             "2026-12-28"),
    # How source wording is read -------------------------------------------
    Decision("W01", "Field rules",
             "Highveld native uses 'native to Gauteng' as a stand-in. Random "
             "Harvest's 'Local to Gauteng' tag counts only if the Red List "
             "does not exclude Gauteng.",
             "Joburg sits on the Highveld, and no source states 'Highveld' "
             "consistently.",
             "6 of 20 rows are N (e.g. Aloe arborescens, see R03).",
             "Highveld native", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W02", "Field rules",
             "Frost wording: 'Frost Hardy' / 'Very hardy' = Hardy; 'Fairly "
             "Hardy' / 'Protect when young' = Moderate; 'Susceptible to "
             "Frost' / 'Delicate' = Tender. 'Will not tolerate severe frost' "
             "= Moderate; 'does not tolerate frost' = Tender. Sentences about "
             "other plants are ignored.",
             "Puts different sources' wording on one 3-step scale.",
             "Searsia lancea was briefly read as Tender from a sentence about "
             "frost-sensitive plants growing under it; fixed.",
             "Frost tolerance", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W03", "Field rules",
             "Drought wording: Random Harvest 'Drought Resistant' = High; "
             "'Drought Hardy' = Medium; 'Needs Watering' = Low. Low otherwise "
             "only from an explicit statement (not seed-sowing advice).",
             "Random Harvest does not define 'Drought Hardy', so the cautious "
             "middle value is used.",
             "11 rows note \"RH 'Drought Hardy' read as Medium\".",
             "Drought tolerance", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W04", "Field rules",
             "Water needs only from explicit statements (e.g. 'water-wise', "
             "'needs regular watering'). High only for Random Harvest's "
             "'Water Plants' category. Wetland-garden tags and watering advice "
             "for seeds or transplants do not count.",
             "Garden-style tags and propagation advice describe how a plant "
             "is used or started, not what it needs once established.",
             "8 of 20 rows are Unknown.",
             "Water needs", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W05", "Field rules",
             "Sizes: only whole-plant sizes count. Flower, leaf, fruit and "
             "bulb sizes and pruning heights are ignored. 'Up to X' gives "
             "max X and min Unknown.",
             "Source text mixes plant and plant-part sizes.",
             "A 5 mm karee fruit size was wrongly read as plant spread; "
             "fixed. Height min is Unknown in 8 rows.",
             "Height min/max, Spread min/max", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("W06", "Field rules",
             "Shape / form only from descriptions of the whole plant.",
             "'Pendulous flower spikes' does not make a plant Weeping.",
             "9 of 20 rows are Unknown.",
             "Shape / form", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W07", "Field rules",
             "Hedge suitability is Good only if a source recommends it for "
             "hedging, and Poor only if a source says it is unsuitable; "
             "otherwise Unknown. 'Clipped' or 'neat hedge' = Formal, 'hedge' "
             "= Informal, 'screen' = Screen.",
             "Hedging is not inferred from a plant's size or habit.",
             "13 of 20 rows are Unknown.",
             "Hedge suitability, Hedge type", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("W08", "Field rules",
             "Garden uses are mapped from Random Harvest's tags (e.g. "
             "'Specimen' = Feature, 'Container Plant' = Container, 'Wetland "
             "and Marsh Gardens' or text about ponds = Pond edge).",
             "Turns nursery tags into a short, filterable list.",
             "1 row (Themeda triandra) is Unknown.",
             "Garden uses", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W09", "Field rules",
             "Flowering months come from Random Harvest's flowering calendar "
             "first; otherwise PlantZAfrica seasons are turned into months "
             "(spring Sep–Nov, summer Dec–Feb, autumn Mar–May, winter "
             "Jun–Aug) and marked as derived.",
             "The calendar is month by month; seasons are coarser.",
             "All 20 trial rows came from the Random Harvest calendar.",
             "Flowering months", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W10", "Field rules",
             "Flowering months (count) is calculated by the script from "
             "Flowering months (Unknown when the months are Unknown). It is "
             "never typed in by hand.",
             "Requested by the owner. Calculating it keeps it in step with "
             "the months.",
             "Lets you filter for long flowering: 7 trial plants flower 9–12 "
             "months a year, and 9 flower 6 months or more.",
             "Flowering months (count)", "Owner – request", "Agreed",
             "2026-12-18"),
    Decision("W11", "Field rules",
             "Pollinators = Y only if a source says the flowers attract or "
             "are visited by bees, butterflies or other insects. Being a "
             "caterpillar host plant or wind-pollinated does not count.",
             "A host plant feeds caterpillars, not pollinators.",
             "Themeda triandra (wind-pollinated grass, butterfly host) is "
             "Unknown.",
             "Pollinators", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W12", "Field rules",
             "Birds only from explicit statements (nectar, fruit, seed, "
             "nesting), plus 'Insects' (see Q02). Random Harvest's 'Bird "
             "Friendly' tag alone is not enough. Butterfly species filled only "
             "when a source names them.",
             "The tag does not say what birds get from the plant.",
             "Birds is Unknown in 7 of 20 rows (13 before 'Insects' was added).",
             "Birds, Butterfly species", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("W13", "Field rules",
             "Maintenance only from explicit statements. 'Easy to grow' does "
             "not mean Low maintenance.",
             "Easy to establish is not the same as little ongoing care.",
             "17 of 20 rows are Unknown.",
             "Maintenance level", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W14", "Field rules",
             "Nursery availability: Common = in Random Harvest's catalogue "
             "AND a source calls it popular, widely grown or readily "
             "available; Specialist = in Random Harvest's catalogue only; "
             "Unknown = not found; Rare only if a source says it is hard to "
             "obtain.",
             "Not being in one catalogue is not proof of rarity.",
             "7 Common, 13 Specialist. Well-known trees such as karee and "
             "white stinkwood show Specialist because no source calls them "
             "widely available, so Specialist may understate availability.",
             "Nursery availability (Gauteng)", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("W15", "Field rules",
             "Common names: language labels are standardised (e.g. 'Afr.', "
             "'Isizulu'), and a name already in the English column is not "
             "repeated under other languages.",
             "Sources label languages inconsistently.",
             "Common name (Zulu / other) is Unknown in 2 rows.",
             "Common name columns", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("W16", "Field rules",
             "Native biomes only when a source names a biome or a habitat "
             "that clearly maps to one; otherwise Unknown. Biomes worked out "
             "from habitat wording are marked as derived.",
             "Avoids guessing biomes from loose wording ('desert-like' is "
             "not Desert).",
             "5 of 20 rows are Unknown.",
             "Native biomes", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("W17", "Field rules",
             "Negated statements are never read as evidence for a value "
             "('does not have an aggressive root system' is Low, not High; 'no "
             "thorns' is not thorns), and plant names such as 'hook-thorn' or "
             "'sweet thorn' do not count as a thorn statement.",
             "Found while adding Witkoppen: the earlier roots rule misread two "
             "PlantZAfrica negations.",
             "Fixed 2 rows already in the Sheet: Buddleja saligna and Searsia "
             "lancea invasive roots High → Low.",
             "Invasive roots, Thorns", "Owner – review",
             "Agreed", "2026-12-28"),
    Decision("W18", "Field rules",
             "A tree recommended in an article on indigenous trees for small or "
             "townhouse gardens is taken as Invasive roots risk = Low, only where "
             "no source gives the roots. It is derived (noted, row at most "
             "Medium); an explicit 'aggressive roots' statement wins (High kept, "
             "noted). Lists are read by hand into "
             "data/reference/small_garden_trees.yaml (list headings only, not "
             "warnings).",
             "Owner's instruction (2026-12-25): such articles imply roots that "
             "won't damage structures; sources rarely state root behaviour "
             "directly.",
             "4 articles (Property24 ×2, Home-Dzine, Estate Living): 28 "
             "recommendations, 13 species, all quotes verified. Trial: only "
             "Buddleja saligna and Dombeya rotundifolia are listed, and both "
             "already had Low from explicit statements, so no values changed.",
             "Invasive roots risk", "Owner – request", "Agreed", "2026-12-25"),
    Decision("W19", "Field rules",
             "Rule fixes from the batch 2 audit: a size followed by a plant part "
             "('20-30 mm wide flower petals'), in a sentence about a part "
             "('Roots fleshy…'), or below 5 cm spread / 3 cm height is not a "
             "plant size; shape words must be whole words ('dome' ≠ "
             "'domesticated'), and 'bush clump', 'planted in clumps', the "
             "plant's own common name and leaf/flower descriptions are not "
             "habit; 'thorns are absent' means no thorns; seed-covering advice "
             "is propagation; a PlantZAfrica 'Family' must be a family name; "
             "nursery colour forms are not synonyms; 'White or common arum "
             "lily' is one name.",
             "Applying the trial-tuned rules to 50 new plants exposed these "
             "errors; each was traced to its source sentence and fixed in the "
             "rule, not by hand.",
             "Fixed before writing, e.g. Barleria spread 0.02–0.03 m removed, "
             "arum lily family 'Common names:' → Araceae, Diospyros thorns "
             "Y → N. All 3,028 evidence quotes in 70 records verified; the "
             "Sheet checked cell-for-cell against the records.",
             "Sizes, Shape / form, Thorns, Water needs, Family, Synonyms, "
             "Common names", "Owner – review", "Agreed",
             "2026-12-29"),
    Decision("W20", "Field rules",
             "Rule fixes from the batch 3 audit. Roots: 'may well lift paving' "
             "means High even if the tap root is mild; 'extensive roots' alone "
             "is not evidence. Sizes: 'height x spread' and 'climbs to' are "
             "read, trunk and flowerhead sizes ignored, and a larger maximum "
             "in the same sentence widens the range. Sentences about another "
             "species, a mistletoe, a companion plant or a named form are "
             "ignored, as are denials. 'Protect young plants from frost' means "
             "Moderate. Mauve/Lilac maps to Purple.",
             "Reading all 50 new plants against their source sentences exposed "
             "these errors; each was fixed in the rule, not by hand.",
             "Fever tree roots Low → High before writing. Earlier rows "
             "corrected too, e.g. Vachellia sieberiana var. woodii frost Hardy "
             "→ Moderate, Heteropyxis height 8 → 10 m. All 5,279 evidence "
             "quotes in 120 records verified.",
             "Invasive roots, Sizes, Shape / form, Frost, Birds, Butterfly "
             "host, Flower colour, Common names", "Owner – review",
             "Agreed", "2026-12-29"),
    Decision("W21", "Field rules",
             "Rule fixes from the batch 4 audit. Frost: tender only when young, "
             "or hurt only by severe frost, means Moderate. Water: advice for "
             "seedlings, cuttings or plants 'until established' is not the "
             "plant's need; a 'Water Plants' tag is set aside if the same "
             "nursery says 'Drought Resistant' and another source says "
             "water-wise. Roots: 'do not plant close to the house' counts only "
             "if the sentence is about roots. Thorns: 'lacks the spines' means "
             "no thorns. Sizes: planting distances and hole sizes are ignored; "
             "'3.5 x 1.5 m', 'occasionally reaching 5 m' and 'four metres "
             "wide' are read. Moths do not count as butterflies.",
             "Reading all 50 new plants against their source sentences exposed "
             "these errors; each was fixed in the rule, not by hand.",
             "Fixed before writing, e.g. Gymnosporia roots High (a sentence "
             "about its smell) → Unknown, Aloe striata thorns Y → N. Earlier "
             "rows corrected too, e.g. Rhamnus prinoides height 4.5 → 8 m, "
             "Erythrina lysistemon 10 → 12 m.",
             "Frost, Water needs, Invasive roots, Thorns, Sizes, Shape / form, "
             "Butterfly host, Birds, Biomes, Common names", "Owner – review",
             "Agreed", "2026-12-29"),
    Decision("W22", "Field rules",
             "Flowering months still come from Random Harvest's calendar first "
             "(W09). New: if a page's text gives months outside the calendar, "
             "Notes says so. With no calendar, months stated in the text are "
             "used before months worked out from seasons. If the nursery's "
             "text and calendar share no month and nothing else decides, the "
             "months are Unknown.",
             "The brief asks for conflicts to be noted; until batch 4 these "
             "were not. Stated months are more exact than seasons.",
             "About 27 rows gain a note. Buddleja salviifolia changes from "
             "Sep–Nov to Jul–Oct; Bauhinia natalensis is Nov–Apr; "
             "Aloiampelos striatula is Unknown (calendar Jul–Sep, text "
             "Nov–Mar).",
             "Flowering months, Flowering months (count), Notes",
             "Owner – review", "Agreed", "2026-12-29"),
    Decision("W23", "Scope",
             "A plant that a source says is not native to South Africa is left "
             "out of the database, even if it was on an approved list.",
             "The database covers South African indigenous plants only.",
             "Ruttya fruticosa removed from batch 5: PlantZAfrica says it is "
             "\"native to East Africa\", and it is not on the Red List. Also left "
             "out: Plumbago zeylanica (a naturalised exotic per the Red List and "
             "PlantZAfrica) and Coleus tenuicaulis (native to Angola). Since "
             "2027-01-01 the quality check scans every plant's sources for such "
             "wording. Gomphocarpus physocarpus is kept by the owner's decision "
             "(2027-01-01): PlantZAfrica calls it an introduced weed, but the Red "
             "List includes it in the South African flora.",
             "All", "Owner – review", "Agreed", "2026-12-29"),
    Decision("W24", "Field rules",
             "Batch 5 reading rules: \"not frost-hardy\" and \"needs protection "
             "from frost\" mean Tender; roots that \"can become aggressive\" mean "
             "High; a nursery size over 10 m for a plant that is not a tree or "
             "climber is treated as a typing error; growth measurements, stem "
             "thickness and flower width are not plant sizes; butterfly names are "
             "read from more sentence patterns; provinces are read even when the "
             "nursery page runs them into the next label.",
             "Found by reading every batch 5 value against its source sentence.",
             "Also corrected 21 values in 20 earlier rows (e.g. Ilex mitis height max "
             "8 to 25 m; Cussonia paniculata now lists Gauteng).",
             "Frost tolerance; Height; Spread; Shape; Butterfly species; "
             "Provinces; Invasive roots risk",
             "Owner – review", "Agreed", "2026-12-29"),
    Decision("W25", "Field rules",
             "Batch 6 reading rules: all common names listed before a language "
             "label are kept; pots or bags for seedlings are not a \"Container\" "
             "use; cliff heights, climate sentences and habitat words (\"thorny "
             "bushveld\", \"deciduous woodland\") do not describe the plant; "
             "flowers that attract sunbirds count as Birds: Nectar; other "
             "\"poisonous\" wording and the nursery's \"Poisonous Plant\" tag "
             "are quoted in Notes.",
             "Found by reading every batch 6 value against its source sentence.",
             "Also corrected earlier rows, mostly by adding common names that had "
             "been missed.",
             "Common names; Garden uses; Height; Shape; Frost tolerance; Birds; "
             "Thorns / spines; Notes",
             "Owner – review", "Agreed", "2026-12-29"),
    Decision("W26", "Field rules",
             "The SANBI Red List fills the plant family, and common names in a "
             "language, only where Random Harvest and PlantZAfrica give none. "
             "Where the nursery misspells a name, the Red List spelling is used "
             "(e.g. Arctotis arctotoides).",
             "It is an authoritative source already cited on almost every row.",
             "Filled families and names in batch 6 and in several earlier rows.",
             "Botanical name; Family; Common names",
             "Owner – review", "Agreed", "2026-12-29"),
    Decision("W27", "Field rules",
             "Reading rules added from batch 7 on: PlantZAfrica's 'Early "
             "Summer' means December and 'Late Summer' February (all of "
             "Dec-Feb when both are listed), used only where no calendar or "
             "months are given; book titles are not watering advice; blooms, "
             "foliage and the frost of a region do not describe the plant; a "
             "named shape ('has a rounded shape') wins over other wording.",
             "Found by reading every new value against its source sentence.",
             "Three earlier rows gain December as a flowering month.",
             "Flowering months; Water needs; Shape; Frost tolerance",
             "Owner – review", "Agreed", "2026-12-29"),
    Decision("W28", "Field rules",
             "Reading rules added from batch 8 on: denials ('never in "
             "grassland', 'bees do not visit') are not read as facts; "
             "sentences about a subspecies, a look-alike or watering in the "
             "first weeks after planting are skipped; impossible nursery sizes "
             "are treated as typing errors; a crown named anywhere on the "
             "PlantZAfrica page counts for Shape; hyphen and spelling variants "
             "of a plant's own name are not listed as synonyms.",
             "Found by reading every new value against its source sentence.",
             "Shape filled for 2 earlier rows; 1 spelling variant removed "
             "from Synonyms.",
             "Biomes; Water needs; Height; Shape; Pollinators; Synonyms",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W29", "Field rules",
             "Reading rules added from batch 9 on: 'adaptable' counts as a soil "
             "type only where the sentence is about soil; soft spines on a fruit "
             "are not Thorns; 'spineless stems' means Thorns N; warnings such as "
             "'never waterlogged' are not a wet-soil preference; bulb and "
             "sapling sizes are not the plant's size; guesses about pollinators "
             "are not used; where the nursery's colour tag (White - Cream) "
             "contradicts its own text ('blue daisies'), the text is used and noted.",
             "Found by reading every new value against its source sentence.",
             "Nine earlier rows corrected (mostly the Adaptable soil label).",
             "Soil; Thorns; Height; Spread; Pollinators; Flower colour",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W30", "Field rules",
             "Rules added from batch 10 on: the plant family comes from the SANBI "
             "Red List first (then PlantZAfrica, then Random Harvest), so that the "
             "family filter follows one naming system (this replaces the family "
             "part of W26); a nursery's 'Drought Resistant' tag alone no longer "
             "gives Low water needs when the plant grows in wet or marshy soil "
             "(Water needs is then Unknown); 'adaptable' must describe the soil "
             "itself, not the plant.",
             "The nursery sometimes files plants under old or wrong families, "
             "and a drought tag contradicts a marsh habitat.",
             "Twenty-two earlier rows corrected. Some Red List families are older "
             "than current usage (Celtis: Ulmaceae; Tulbaghia: Alliaceae).",
             "Family; Water needs; Soil",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W31", "Field rules",
             "Rules added from batch 11 on: when a source page is about a named "
             "garden selection, the row stays under the species and Notes name "
             "the selection; 'rock garden' counts as Rockery; feeding a host "
             "plant, or a guess about which insects visit, is not wildlife "
             "evidence; watering advice for planting day only is not a Water "
             "needs value; 'protect from frost' means Tender; a height given "
             "with a plus-minus sign or as 'approximately' is used.",
             "These wordings were missed or misread in batch 11.",
             "Nine earlier rows corrected. Garden details of a selection can "
             "differ from the wild species (for example a smaller size).",
             "Synonyms; Garden uses; Butterflies; Pollinators; Water needs; "
             "Frost; Height",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W32", "Field rules",
             "Rules added from batch 12 on: 'relatively' or 'mildly' frost "
             "resistant means Moderate, and 'very sensitive to frost' means "
             "Tender; bristles on the fruit are not thorns; the size of a pod or "
             "of a divided clump is not the plant's spread; butterfly names are "
             "read from lists of two or more. When the Red List lists only one "
             "subspecies or variety of a plant, that page is used for the plant's "
             "family, provinces and Highveld native status (batches 6 on). When "
             "the Red List treats a nursery "
             "name as a synonym, the row uses the Red List name and keeps the "
             "nursery name under Synonyms.",
             "These wordings were missed or misread in batch 12, and the "
             "subspecies page gives facts the genus list does not.",
             "Ten earlier rows corrected; Bauhinia petersiana and Clematopsis "
             "scabiosifolia are now confirmed as Gauteng natives. Example of a "
             "synonym: Silene bellidioides is entered as Silene undulata.",
             "Frost; Thorns; Spread; Butterfly species; Botanical name; Family; "
             "Native provinces; Highveld native",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W33", "Field rules",
             "Rules added from batch 13 on: advice to 'protect the plants against "
             "frost', 'tender to half-hardy', 'may not be frost-hardy' and "
             "'suitable for frost-free gardens' all mean Tender; one grower's "
             "report of no frost damage is not used. When no source gives a flower "
             "colour field, the colour is read from Random Harvest's description "
             "('greenish-yellow flowers'). A maximum height given as 'but can reach "
             "a height of 20 m' counts.",
             "These wordings were missed or misread in batch 13. The most "
             "conservative frost value is used where sources conflict, as asked in "
             "the brief.",
             "Eight earlier rows corrected: Cotyledon barbeyi, Elegia capensis and "
             "Erythrophysa transvaalensis change from Hardy to Tender; five rows "
             "gain a flower colour.",
             "Frost; Flower colour; Height; Growth rate; Thorns; Garden uses",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W34", "Field rules",
             "Rules added from batch 14 on: 'semi-hardy' and 'half-hardy' in "
             "PlantZAfrica's text mean Moderate frost tolerance, and 'not resistant "
             "to frost' means Tender; a plant PlantZAfrica types as Aquatic has High "
             "water needs; Random Harvest's tag 'Aggressive root system' counts as "
             "High root risk. If the nursery still lists a plant but its page no "
             "longer exists, the other sources are used.",
             "These wordings were missed or misread in batch 14.",
             "Three earlier rows corrected: Aloe globuligemma (Unknown to Moderate), "
             "Crassula spathulata and Ornithogalum conicum (Hardy to Moderate). The note "
             "for Vachellia sieberiana var. woodii now shows the second height source.",
             "Frost; Water needs; Invasive roots; Height; Spread; Butterfly species",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W35", "Field rules",
             "Rules added from batch 15 on: Tree SA's sentence that a fruit 'may be "
             "poisonous to man and dogs' counts as Toxic for pets; when a nursery "
             "page has a description but no table of attributes, plant type and "
             "sun are read from the description; 'grows very slowly' means Slow and "
             "'moderately quick-growing' means Medium; spines on a fruit are not "
             "thorns; 'food for caterpillars' without naming a butterfly is not "
             "counted as a butterfly host. When the Red List treats a nursery "
             "name as a synonym, the Red List name is used (as in W32).",
             "These wordings were missed or misread in batch 15. The more cautious "
             "value is used for pet safety.",
             "Two earlier rows gain a plant type: Dianthus mooiensis (Perennial) and "
             "Euphorbia restricta (Succulent). Rauvolfia caffra is marked Toxic. Name "
             "examples: Canthium armatum (sold as Plectroniella armata), Ruspolia "
             "australis (Ruspolia hypocrateriformis), Vepris trichocarpa (Teclea "
             "gerrardii).",
             "Pet toxicity; Plant type; Sun; Growth rate; Thorns; Butterfly host; Height; Spread",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W36", "Field rules",
             "The Red List page of a plant's only listed subspecies or variety (W32) "
             "is now used for batches 2-5 as well, so the rule covers the whole Sheet.",
             "13 plants from batches 2-5 had only the genus list, which gives no "
             "provinces. The owner approved the 13 extra downloads.",
             "Apodytes dimidiata and Crocosmia aurea are now confirmed as Gauteng "
             "natives and are no longer NOT YET PROVEN. Gladiolus dalenii changes from "
             "native to not native: Random Harvest calls it local to Gauteng, but the "
             "Red List leaves Gauteng out. Provinces corrected in eight of the 13 rows; "
             "provinces only another source gives are named in the Notes.",
             "Native provinces; Biomes; Highveld native; Conservation status",
             "Owner – review", "Agreed", "2026-12-30"),
    Decision("W37", "Field rules",
             "New Pet toxicity value 'Poisonous – dogs not confirmed': a source gives "
             "a poison warning (for people, livestock or in general) but does not "
             "mention dogs. It never replaces Toxic or Mildly toxic. The warning is "
             "quoted in Notes, so strong and weak warnings can be told apart.",
             "These plants showed Unknown, so a filter for dog-safe plants could miss "
             "a very poisonous plant. The owner saw the full list and approved it.",
             "57 plants marked (e.g. Boophone disticha, Gloriosa superba). Six of them "
             "had no warning in Notes before: Asparagus densiflorus, Chironia laxa, "
             "Hypericum revolutum, Philenoptera violacea, Phyllanthus reticulatus and "
             "Stapelia gigantea. Unknown still does not mean safe. Replaces the part of "
             "W25 and R06 that kept such warnings in Notes only.",
             "Pet toxicity (dogs); Notes",
             "Owner – review", "Agreed", "2026-12-30"),

    Decision("W38", "Field rules",
             "Rules added from batch 16 on. When the Red List assesses only a "
             "plant's subspecies or varieties, the page of each one is read: a "
             "province of any of them counts for the plant, and Notes name the ones "
             "found in Gauteng. A plant in the grass family with no plant type in the "
             "sources is typed Grass. 'Does not tolerate extreme frost' means "
             "Moderate; 'frost- and drought-tolerant' means Hardy; 'cultivation in "
             "frost-free locations' means Tender. 'Water often' and 'generous with "
             "water' mean Medium water needs, even with a drought tag. Roots anchored "
             "in cracks between rocks are not a root risk.",
             "Batch 16 comes from outside the nursery catalogue, so it leans on the "
             "Red List and PlantZAfrica. Found by reading every value against its "
             "source sentence.",
             "11 batch 16 plants confirmed as Gauteng natives, e.g. Protea caffra and "
             "Lithops lesliei. Extended on 2026-12-31 to 81 older plants with several "
             "subspecies. If some subspecies have no province list, the Red List "
             "cannot rule a province out, so provinces from PlantZAfrica and Random "
             "Harvest are added too and Notes say so (e.g. Gardenia volkensii).",
             "Native provinces; Biomes; Family; Highveld native; Plant type; Frost; Water needs; Invasive roots",
             "Owner – review", "Agreed", "2026-12-30"),

    Decision("W39", "Field rules",
             "Wording rules added from batch 17 on. Water needs: 'does not "
             "require much water' or 'not a lot of water' means Low; 'moderate "
             "water' means Medium. Frost: 'tolerant of frost' means Hardy; 'does "
             "not handle heavy frost' means Moderate; 'needs a frost-free "
             "environment' or 'must be protected from frost' means Tender. 'Dies "
             "back and is not affected by frost' also means Hardy. The word "
             "'hardy' alone, with no mention of frost, stays Unknown. Heights "
             "printed as '1 200 mm' are now read. Sizes of cuttings, flower heads "
             "and pots are not used as plant sizes.",
             "Found by reading every batch 17 value against its source sentence.",
             "Also filled gaps in six older plants: Brachylaena rotundata, "
             "Elionurus muticus, Euphorbia clavarioides, Heteropogon contortus, "
             "Melinis repens and Nuxia congesta. Heteropogon contortus moved from "
             "High to Medium confidence.",
             "Water needs; Frost; Height; Spread", "Owner – review",
             "Agreed", "2026-12-31"),
    Decision("W40", "Scope",
             "Of the 25 plants held back from earlier batches, 11 were added "
             "(batch 26) and 14 are left out. Left out as weeds or nuisance "
             "plants: Commelina benghalensis, Cyathula uncinulata, Helichrysum "
             "argyrosphaerum, Sesamum senecioides, Setaria verticillata. Not "
             "native: Portulaca oleracea. Too poisonous: Drimia sanguinea. "
             "Hardly grown or very hard to grow: Brachycorythis conica, Disa "
             "nivea, Holothrix randii, Orthanthera jasminiflora, Pachycarpus "
             "natalensis, Protea cryophila, Stenostelma umbelliferum.",
             "The owner saw the list of 25 with a reason for each and agreed "
             "to the recommendation.",
             "Six of the 11 are cycads. Their Notes say a permit is needed to "
             "have one, and they are marked Toxic for dogs under rule Q04.",
             "All", "Owner – review", "Agreed", "2027-01-01"),

    # Setup and process ------------------------------------------------------
    Decision("T01", "Setup",
             "Claude's Google Sheets connector writes to the Sheet, instead "
             "of a Google Cloud service account.",
             "Owner preferred the simpler route.",
             "No key file is needed; .env holds only the Sheet ID.",
             "—", "Owner – setup", "Agreed", "2026-12-17"),
    Decision("T02", "Setup",
             "Rows are matched on Botanical name. IDs (P0001…) are assigned "
             "once and never reused, so re-running updates rows instead of "
             "duplicating them.",
             "Project brief.",
             "Every re-run test so far: 0 added, 0 updated, 20 unchanged.",
             "ID, Botanical name", "Owner – brief", "Agreed", "2026-12-17"),
    Decision("T03", "Setup",
             "Corrections go in override files (data/overrides/<plant>.yaml), "
             "not straight into the Plants tab.",
             "The script rewrites rows from its records, so a hand edit in "
             "the Sheet would be overwritten on the next update.",
             "No overrides used yet.",
             "All data columns", "Owner – review", "Agreed",
             "2026-12-28"),
    Decision("T04", "Setup",
             "The GitHub code repository is public.",
             "Owner decision.",
             "Anyone can see the code and plant records; no credentials are "
             "stored in it.",
             "—", "Owner – review", "Agreed", "2026-12-18"),
    Decision("T05", "Setup",
             "Fetch politely: at least 10 seconds between requests to the "
             "same site, follow robots.txt, keep a local copy of each page, "
             "and stop at once if a site blocks or rate-limits.",
             "Project brief asked for rate-limited fetching.",
             "Pages are not fetched twice; checks re-read the saved copies.",
             "—", "Owner – brief", "Agreed", "2026-12-17"),
    Decision("T06", "Setup",
             "A standard browser identifier is used for pza.sanbi.org and "
             "redlist.sanbi.org; other sites see an honest bot identifier.",
             "SANBI's firewall rejects non-browser clients.",
             "Without it no SANBI data could be read.",
             "—", "Owner – review", "Agreed", "2026-12-17"),
    Decision("T07", "Setup",
             "Random Harvest pages are read with plain page loads only (no "
             "form submissions).",
             "A form submission once caused an error on their website.",
             "The plant list was built from alphabet pages (804 plants).",
             "—", "Owner – review", "Agreed", "2026-12-28"),
    # Open questions ---------------------------------------------------------
    Decision("Q01", "Sources",
             "Extra sources for the mostly-Unknown columns: Witkoppen (R06), "
             "Botha & Penrith for pet toxicity (R07), Tree SA for trees (R08).",
             "Review question 10, answer (a), then Tree SA after confirmation.",
             "See R06–R08.",
             "Pet toxicity, Spread, Thorns, Maintenance, Invasive roots",
             "Owner – review", "Agreed", "2026-12-25"),
    Decision("Q03", "Field rules",
             "A genus named in Botha & Penrith (2009) gives Pet toxicity = "
             "'Mildly toxic' (derived, noted), but only after the passage has "
             "been read and the genus marked reviewed in "
             "data/reference/botha_penrith_2009.yaml. Unreviewed genera are "
             "flagged in Notes and left Unknown. Catnip (Nepeta) is excluded: "
             "the paper calls it harmless.",
             "Review question 11, answer (b). Reviewing each passage avoids "
             "applying a value nobody has read (the PDF's two-column layout "
             "makes automatic reading unreliable).",
             "55 genera listed, 1 reviewed (Crinum). Trial: Crinum bulbispermum "
             "= Mildly toxic, quote verified against the PDF.",
             "Pet toxicity (dogs)", "Owner – review", "Agreed", "2026-12-25"),
    Decision("Q04", "Field rules",
             "Pet toxicity from the Botha & Penrith (2009) review is 'Toxic' "
             "where the reviewed passage describes deaths or severe poisoning in "
             "dogs or cats, otherwise 'Mildly toxic'. Both quotes go in Notes.",
             "Review question 12, answer (a): the cautious choice; 'Mildly "
             "toxic' would understate cycads, chinkerinchee and the "
             "cardiac-glycoside plants.",
             "Crinum bulbispermum moved Mildly toxic → Toxic: the garden-lily "
             "passage says \"in severe cases … the affected animal may not "
             "recover\".",
             "Pet toxicity (dogs)", "Owner – review", "Agreed", "2026-12-25"),
    Decision("Q05", "Field rules",
             "Clivia, Cotyledon and Kalanchoe are set to Toxic for dogs from "
             "the Botha & Penrith (2009) review, under rule Q04.",
             "The paper describes severe poisoning for these genera. The "
             "owner chose a plain Toxic, so the paper's milder remark on "
             "Clivia ('rarely causes poisoning') is not shown in Notes.",
             "Clivia miniata, Cotyledon orbiculata and Kalanchoe thyrsiflora "
             "are Toxic.",
             "Pet toxicity (dogs)", "Owner – review", "Agreed",
             "2026-12-29"),
    Decision("Q02", "Field rules",
             "'Insects' is a Birds option: added whenever a source says the "
             "plant attracts insects (food for insect-eating birds). It is "
             "derived, so it is named in Notes and caps the row at Medium "
             "confidence.",
             "Review question 8, answer (c). Random Harvest and PlantZAfrica "
             "often say a plant attracts insects; some name insect-eating "
             "birds outright.",
             "10 trial plants gained 'Insects' (e.g. Buddleja saligna: \"The "
             "flowers attract insects (especially moths) and therefore insect "
             "feeding birds\"). Confidence unchanged (all already Medium).",
             "Birds; Notes", "Owner – review", "Agreed", "2026-12-24"),

]


def values() -> list[list[str]]:
    """Rows for the Assumptions & Decisions tab, header first."""
    rows = [HEADERS]
    for d in DECISIONS:
        rows.append([d.id, d.area, d.decision, d.why, d.effect, d.columns,
                     d.decided_by, d.status, d.date])
    return rows


def check() -> list[str]:
    """Problems with the log itself (unique IDs, allowed values)."""
    errs, seen = [], set()
    for d in DECISIONS:
        if d.id in seen:
            errs.append(f"Duplicate decision ID {d.id}")
        seen.add(d.id)
        if d.decided_by not in DECIDED_BY:
            errs.append(f"{d.id}: 'Decided by' value {d.decided_by!r} not allowed")
        if d.status not in STATUS:
            errs.append(f"{d.id}: status {d.status!r} not allowed")
    return errs
