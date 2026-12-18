"""Build Google Sheets payloads (tab layout, dropdowns, rows) from the schema.

Writing to the Sheet is done through Claude's Google Sheets connector, so
this module produces plain JSON: lists of batchUpdate requests and 2-D
value grids. Nothing here talks to Google directly.
"""

from __future__ import annotations

from . import schema

# Fixed sheet (tab) IDs so requests can reference them predictably.
TAB_IDS = {"Plants": 0, "Lookups": 1, "Data Dictionary": 2,
           "Sources": 3, "Changelog": 4, "Assumptions & Decisions": 5}

SOURCES_HEADERS = ["Source ID", "Source", "Publisher", "URL", "Priority",
                   "Used for", "Status", "Access notes", "Date first used"]
CHANGELOG_HEADERS = ["Date", "Run ID", "Command", "Action",
                     "Rows affected", "Details"]
DICTIONARY_HEADERS = ["Column", "Group", "Type", "Definition",
                      "Units / format", "Allowed values", "Multi-select",
                      "How values are sourced or derived"]

HEADER_BG = {"red": 0.20, "green": 0.40, "blue": 0.24}   # dark green
HEADER_FG = {"red": 1.0, "green": 1.0, "blue": 1.0}



def safe_cell(v):
    """Cells are written with USER_ENTERED semantics, where a leading
    apostrophe is swallowed as a text marker and = + - @ start a formula.
    Escape such text so it shows exactly as written."""
    if isinstance(v, str) and v[:1] in ("'", "=", "+", "@") or (
            isinstance(v, str) and v[:1] == "-" and not v[1:2].isdigit()):
        return "'" + v
    return v


def safe_rows(rows):
    return [[safe_cell(c) for c in r] for r in rows]


def col_letter(index: int) -> str:
    """0-based column index -> A1 letter (0 -> A, 26 -> AA)."""
    letters = ""
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        letters = chr(65 + rem) + letters
    return letters


LOOKUP_ORDER = list(schema.LOOKUPS)


def lookup_range(name: str) -> str:
    """Absolute A1 range on the Lookups tab holding one lookup's values."""
    col = col_letter(LOOKUP_ORDER.index(name))
    last = 1 + len(schema.LOOKUPS[name])
    return f"=Lookups!${col}$2:${col}${last}"


def lookup_title(name: str) -> str:
    """Header for a Lookups column: the Plants columns that use it."""
    users = [c.header for c in schema.COLUMNS if c.lookup == name]
    return " | ".join(users) if users else name


def lookups_values() -> list[list[str]]:
    depth = max(len(v) for v in schema.LOOKUPS.values())
    grid = [[lookup_title(n) for n in LOOKUP_ORDER]]
    for r in range(depth):
        grid.append([vals[r] if r < len(vals) else ""
                     for vals in schema.LOOKUPS.values()])
    return grid


def dictionary_values() -> list[list[str]]:
    rows = [DICTIONARY_HEADERS]
    for c in schema.COLUMNS:
        allowed = ", ".join(schema.LOOKUPS[c.lookup]) if c.lookup else (
            "Number or Unknown" if c.kind == "number" else
            "Date (YYYY-MM-DD)" if c.kind == "date" else "Free text")
        rows.append([c.header, c.group, c.kind, c.definition, c.units,
                     allowed, "Yes" if c.kind == "multi" else "No", c.rule])
    rows.append([""] * len(DICTIONARY_HEADERS))
    rows.append(["General notes"] + [""] * (len(DICTIONARY_HEADERS) - 1))
    for title, text in schema.DICTIONARY_NOTES:
        rows.append([title, "", "", text] + [""] * (len(DICTIONARY_HEADERS) - 4))
    return rows


def _grid(sheet_id, r0, r1, c0, c1):
    return {"sheetId": sheet_id, "startRowIndex": r0, "endRowIndex": r1,
            "startColumnIndex": c0, "endColumnIndex": c1}


def _header_format(sheet_id: int, ncols: int) -> dict:
    return {"repeatCell": {
        "range": _grid(sheet_id, 0, 1, 0, ncols),
        "cell": {"userEnteredFormat": {
            "textFormat": {"bold": True, "foregroundColorStyle":
                           {"rgbColor": HEADER_FG}},
            "backgroundColorStyle": {"rgbColor": HEADER_BG},
            "wrapStrategy": "WRAP", "verticalAlignment": "MIDDLE"}},
        "fields": "userEnteredFormat.textFormat,"
                  "userEnteredFormat.backgroundColorStyle,"
                  "userEnteredFormat.wrapStrategy,"
                  "userEnteredFormat.verticalAlignment"}}


def structure_requests(plants_rows: int = 1000) -> list[dict]:
    """Tabs, sizes, frozen headers, header styling and column widths."""
    ncols = len(schema.COLUMNS)
    reqs: list[dict] = [
        {"updateSpreadsheetProperties": {
            "properties": {"timeZone": "Africa/Johannesburg"},
            "fields": "timeZone"}},
        {"updateSheetProperties": {
            "properties": {"sheetId": 0, "title": "Plants",
                           "gridProperties": {"rowCount": plants_rows,
                                              "columnCount": ncols,
                                              "frozenRowCount": 1,
                                              "frozenColumnCount": 2}},
            "fields": "title,gridProperties.rowCount,gridProperties.columnCount,"
                      "gridProperties.frozenRowCount,"
                      "gridProperties.frozenColumnCount"}},
    ]
    others = {"Lookups": (60, len(schema.LOOKUPS)),
              "Data Dictionary": (80, len(DICTIONARY_HEADERS)),
              "Sources": (100, len(SOURCES_HEADERS)),
              "Changelog": (500, len(CHANGELOG_HEADERS))}
    for title, (rows, cols) in others.items():
        reqs.append({"addSheet": {"properties": {
            "sheetId": TAB_IDS[title], "title": title, "index": TAB_IDS[title],
            "gridProperties": {"rowCount": rows, "columnCount": cols,
                               "frozenRowCount": 1}}}})
    for title, sid in TAB_IDS.items():
        cols = ncols if title == "Plants" else others[title][1]
        reqs.append(_header_format(sid, cols))
    for i, c in enumerate(schema.COLUMNS):
        reqs.append({"updateDimensionProperties": {
            "range": {"sheetId": 0, "dimension": "COLUMNS",
                      "startIndex": i, "endIndex": i + 1},
            "properties": {"pixelSize": c.width}, "fields": "pixelSize"}})
    widths = {"Data Dictionary": [190, 120, 70, 380, 160, 300, 90, 380],
              "Sources": [80, 260, 200, 320, 70, 260, 90, 320, 110],
              "Changelog": [100, 170, 260, 130, 100, 480],
              "Lookups": [150] * len(schema.LOOKUPS)}
    for title, ws in widths.items():
        for i, w in enumerate(ws):
            reqs.append({"updateDimensionProperties": {
                "range": {"sheetId": TAB_IDS[title], "dimension": "COLUMNS",
                          "startIndex": i, "endIndex": i + 1},
                "properties": {"pixelSize": w}, "fields": "pixelSize"}})
    reqs.append({"repeatCell": {
        "range": _grid(TAB_IDS["Data Dictionary"], 1, 80, 0,
                       len(DICTIONARY_HEADERS)),
        "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP",
                                       "verticalAlignment": "TOP"}},
        "fields": "userEnteredFormat.wrapStrategy,"
                  "userEnteredFormat.verticalAlignment"}})
    return reqs


def validation_requests(plants_rows: int = 1000) -> list[dict]:
    """Dropdowns (from Lookups), number/date checks and the filter."""
    reqs: list[dict] = []
    for i, c in enumerate(schema.COLUMNS):
        rng = _grid(0, 1, plants_rows, i, i + 1)
        letter = col_letter(i)
        rule = None
        if c.lookup:
            rule = {"condition": {"type": "ONE_OF_RANGE",
                                  "values": [{"userEnteredValue":
                                              lookup_range(c.lookup)}]},
                    "strict": True, "showCustomUi": True}
            if c.kind == "multi":
                rule["condition"]["allowMultipleSelections"] = True
                rule["customUiMode"] = "CHIP"
        elif c.kind == "number":
            rule = {"condition": {"type": "CUSTOM_FORMULA", "values": [
                {"userEnteredValue":
                 f'=OR(ISNUMBER({letter}2),{letter}2="Unknown")'}]},
                "strict": True,
                "inputMessage": ("A number in metres, or Unknown" if c.units == "metres"
                                 else "A whole number, or Unknown")}
        elif c.kind == "date":
            rule = {"condition": {"type": "DATE_IS_VALID"}, "strict": True}
        if rule:
            reqs.append({"setDataValidation": {"range": rng, "rule": rule}})
    reqs.append({"setBasicFilter": {"filter": {
        "range": _grid(0, 0, plants_rows, 0, len(schema.COLUMNS))}}})
    # Number format for size columns and the date column.
    for i, c in enumerate(schema.COLUMNS):
        if c.kind in ("number", "date"):
            pattern = ({"type": "NUMBER", "pattern": "0.0#" if c.units == "metres" else "0"}
                       if c.kind == "number" else
                       {"type": "DATE", "pattern": "yyyy-mm-dd"})
            reqs.append({"repeatCell": {
                "range": _grid(0, 1, plants_rows, i, i + 1),
                "cell": {"userEnteredFormat": {"numberFormat": pattern}},
                "fields": "userEnteredFormat.numberFormat"}})
    return reqs


STATUS_COLOURS = {"Agreed": {"red": 0.85, "green": 0.94, "blue": 0.85},
                  "In use – not reviewed": {"red": 1.0, "green": 0.95, "blue": 0.80},
                  "Open question": {"red": 0.98, "green": 0.85, "blue": 0.83}}


def decisions_tab_requests(rows: int = 200) -> list[dict]:
    """Create and lay out the Assumptions & Decisions tab (run once)."""
    from . import decisions
    sid = TAB_IDS["Assumptions & Decisions"]
    ncols = len(decisions.HEADERS)
    reqs: list[dict] = [{"addSheet": {"properties": {
        "sheetId": sid, "title": "Assumptions & Decisions", "index": 3,
        "gridProperties": {"rowCount": rows, "columnCount": ncols,
                           "frozenRowCount": 1, "frozenColumnCount": 1}}}},
        _header_format(sid, ncols)]
    for i, w in enumerate(decisions.WIDTHS):
        reqs.append({"updateDimensionProperties": {
            "range": {"sheetId": sid, "dimension": "COLUMNS",
                      "startIndex": i, "endIndex": i + 1},
            "properties": {"pixelSize": w}, "fields": "pixelSize"}})
    reqs.append({"repeatCell": {
        "range": _grid(sid, 1, rows, 0, ncols),
        "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP",
                                       "verticalAlignment": "TOP"}},
        "fields": "userEnteredFormat.wrapStrategy,"
                  "userEnteredFormat.verticalAlignment"}})
    for col, options, colours in (
            (decisions.HEADERS.index("Decided by"), decisions.DECIDED_BY, {}),
            (decisions.HEADERS.index("Status"), decisions.STATUS, STATUS_COLOURS)):
        vals = []
        for o in options:
            v = {"userEnteredValue": o}
            if o in colours:
                v["dropdownStyle"] = {"backgroundColorStyle": {"rgbColor": colours[o]}}
            vals.append(v)
        reqs.append({"setDataValidation": {
            "range": _grid(sid, 1, rows, col, col + 1),
            "rule": {"condition": {"type": "ONE_OF_LIST", "values": vals},
                     "strict": True, "showCustomUi": True,
                     "customUiMode": "CHIP"}}})
    reqs.append({"setBasicFilter": {"filter": {
        "range": _grid(sid, 0, rows, 0, ncols)}}})
    return reqs


def decisions_values() -> list[list[str]]:
    from . import decisions
    return safe_rows(decisions.values())
