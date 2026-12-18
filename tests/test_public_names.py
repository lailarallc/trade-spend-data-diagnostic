"""The public snapshot and the workbook built from it carry labels, not real names or bare IDs."""

import re
import sqlite3
from pathlib import Path

import pytest
from openpyxl import load_workbook

from scripts.relabel_snapshot import PARTNERS
from workbook.labels import PUBLIC_IDS, display_name

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "cinderhaven-data" / "data" / "cinderhaven_product_master.db"
WORKBOOK = ROOT / "output" / "trade_spend_diagnostic.xlsx"
REAL = re.compile(r"walmart|costco|whole.?foods|kroger|sprouts|unfi|kehe|fedex|\busps\b|\bups\b|r\+l", re.I)


def test_every_public_id_has_a_label():
    written = {f"RET-{new}": key for key, (new, _, _) in PARTNERS.items() if new}
    assert written == PUBLIC_IDS
    for public_id in PUBLIC_IDS:
        assert display_name(public_id) != public_id


@pytest.mark.skipif(not DB.exists(), reason="snapshot not downloaded")
def test_snapshot_has_no_real_names():
    conn = sqlite3.connect(DB)
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    for t in tables:
        for col in [r[1] for r in conn.execute(f'PRAGMA table_info("{t}")')]:
            assert not REAL.search(col), f"{t}.{col}"
            for (v,) in conn.execute(f'SELECT DISTINCT "{col}" FROM "{t}" WHERE typeof("{col}") = \'text\''):
                assert not REAL.search(v), f"{t}.{col}: {v}"
    for (v,) in conn.execute("SELECT DISTINCT auditor_name FROM post_audit_claims"):
        assert v.startswith("Recovery auditor "), v


@pytest.mark.skipif(not WORKBOOK.exists(), reason="workbook not built")
def test_workbook_cells_show_labels():
    for ws in load_workbook(WORKBOOK, read_only=True):
        for row in ws.iter_rows(values_only=True):
            for v in row:
                if isinstance(v, str):
                    assert not REAL.search(v) and "RET-" not in v, f"{ws.title}: {v}"
