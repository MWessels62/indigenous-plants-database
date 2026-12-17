"""Project settings. The Sheet ID is read from .env (never committed).

If .env is missing (e.g. a fresh clone), find the Sheet in Google Drive by
its title, SHEET_TITLE, and put its ID in .env as SPREADSHEET_ID=...
"""

import os
from pathlib import Path

SHEET_TITLE = "SA Indigenous Plants – Johannesburg"

_env = Path(__file__).resolve().parents[1] / ".env"
if _env.exists():
    for line in _env.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

SPREADSHEET_ID = os.environ.get("SPREADSHEET_ID", "")
