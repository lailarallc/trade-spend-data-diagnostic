"""Locate the Cinderhaven SQLite snapshot the workbook is built from.

The data is a published download, not something this repo generates. The old
generator scripts were removed on 2026-12-18; see DECISIONS.md.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT_DB = ROOT / "cinderhaven-data" / "data" / "cinderhaven_product_master.db"


def find_database() -> Path:
    if SNAPSHOT_DB.exists():
        return SNAPSHOT_DB
    raise FileNotFoundError(
        f"No Cinderhaven database at {SNAPSHOT_DB}. "
        "Download the published snapshot first: see Quick start in README.md."
    )
