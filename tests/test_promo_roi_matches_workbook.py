"""promo_performance.sql must give the workbook's ROI for every promotion.

The workbook's ROI lives in Excel formulas (Tab 3), which openpyxl does not
calculate. This test evaluates those formulas from the saved file, so it checks
what Excel shows, not a copy of the Python that wrote it.
"""

import contextlib
import re
import sqlite3
from pathlib import Path

import pytest
from openpyxl import load_workbook
from openpyxl.utils import column_index_from_string

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "cinderhaven-data" / "data" / "cinderhaven_product_master.db"
WORKBOOK = ROOT / "output" / "trade_spend_diagnostic.xlsx"
SQL = ROOT / "sql" / "promo_roi" / "promo_performance.sql"

pytestmark = pytest.mark.skipif(not (DB.exists() and WORKBOOK.exists()),
                                reason="baked database or workbook artifact not present")

COL_ID, COL_PLANNED, COL_ACTUAL, COL_PRE, COL_DURING, COL_INCR, COL_REV, COL_ROI = 2, 8, 9, 10, 11, 13, 14, 15


def _average(values):
    numbers = [v for v in values if isinstance(v, (int, float))]  # AVERAGE skips blanks and text
    return sum(numbers) / len(numbers) if numbers else None


def _workbook_rois(window):
    ws = load_workbook(WORKBOOK)["Promo Efficacy"]
    rois = {}
    for row in range(11, ws.max_row + 1):
        promo_id = ws.cell(row, COL_ID).value
        if not str(promo_id or "").startswith("PROMO-"):
            break
        if ws.cell(row, COL_ROI).value is None:
            continue  # No POS: the workbook shows no ROI
        cell = lambda col: ws.cell(row, col).value  # noqa: E731

        last_pre = re.fullmatch(rf"=AVERAGE\(OFFSET\(([A-Z]+){row},0,1-\$D\$5,1,\$D\$5\)\)", cell(COL_PRE))[1]
        end = column_index_from_string(last_pre)
        pre = _average(ws.cell(row, c).value for c in range(end - window + 1, end + 1))

        first, last = re.fullmatch(rf"=AVERAGE\(([A-Z]+){row}:([A-Z]+){row}\)", cell(COL_DURING)).groups()
        during = _average(ws.cell(row, c).value for c in
                          range(column_index_from_string(first), column_index_from_string(last) + 1))

        weeks = int(re.fullmatch(rf"=\(K{row}-J{row}\)\*(\d+)", cell(COL_INCR))[1])
        asp = float(re.fullmatch(rf"=M{row}\*([\d.]+)", cell(COL_REV))[1])
        cost_col = re.fullmatch(rf'=IFERROR\(N{row}/([HI]){row},""\)', cell(COL_ROI))[1]
        cost = cell(COL_ACTUAL if cost_col == "I" else COL_PLANNED)

        if pre is None or during is None or not cost:
            continue  # IFERROR leaves the cell blank
        rois[promo_id] = (during - pre) * weeks * asp / cost
    return rois


@pytest.mark.parametrize("window", [4, 1, 12])
def test_every_promotion_has_the_same_roi_in_sql_and_workbook(window):
    with contextlib.closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        sql = {r["promo_id"]: r["roi"] for r in conn.execute(SQL.read_text("utf-8"), {"window": window})}
    workbook = _workbook_rois(window)
    assert workbook
    assert sql.keys() == workbook.keys()
    for promo_id, roi in workbook.items():
        assert sql[promo_id] == pytest.approx(roi, rel=1e-9, abs=1e-9), promo_id
