"""Each promo charge counts once, however many promotions it fits."""

import contextlib
import sqlite3
from pathlib import Path

import pytest
from openpyxl import load_workbook

from workbook import tab_promo_efficacy

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "cinderhaven-data" / "data" / "cinderhaven_product_master.db"
WORKBOOK = ROOT / "output" / "trade_spend_diagnostic.xlsx"
MATCHED_SQL = ROOT / "sql" / "promo_roi" / "matched_promo_deductions.sql"
PERFORMANCE_SQL = ROOT / "sql" / "promo_roi" / "promo_performance.sql"

REAL_TOTAL = 95_026.99  # $95,027 rounded; every matching charge, counted once


def _performance_costs(conn):
    return {r["promo_id"]: r["actual_cost"] for r in conn.execute(PERFORMANCE_SQL.read_text("utf-8"), {"window": 4})}


def _matched_costs(conn):
    return {r["promo_id"]: r["actual_cost"] for r in conn.execute(MATCHED_SQL.read_text("utf-8"))}


@pytest.mark.skipif(not DB.exists(), reason="baked database not present")
def test_allocated_total_equals_real_total_to_the_cent():
    with contextlib.closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as conn:
        conn.row_factory = sqlite3.Row
        real = conn.execute("""
            SELECT SUM(amount) FROM deductions d
            WHERE deduction_type = 'promo_billback' AND EXISTS (
                SELECT 1 FROM promotions p WHERE p.retailer = d.retailer
                AND d.deduction_date BETWEEN date(p.start_week, '-14 days')
                                         AND date(p.end_week, '+90 days'))
        """).fetchone()[0]
        sql = _matched_costs(conn)
        performance = _performance_costs(conn)
    workbook = {p["promo_id"]: p["actual_cost"]
                for p in tab_promo_efficacy._query_promo_data(DB)["promos"]
                if p["actual_cost"] is not None}
    assert round(real, 2) == REAL_TOTAL
    assert round(sum(sql.values()), 2) == REAL_TOTAL
    assert round(sum(workbook.values()), 2) == REAL_TOTAL
    # promo_performance leaves out promos with no baseline; the rest must agree.
    assert performance and performance == pytest.approx({k: sql[k] for k in performance})


@pytest.mark.skipif(not WORKBOOK.exists(), reason="workbook artifact not present")
def test_workbook_file_actual_cost_column_totals_the_real_total():
    ws = load_workbook(WORKBOOK)["Promo Efficacy"]
    total = 0.0
    for row in range(11, ws.max_row + 1):
        if not str(ws.cell(row, 2).value or "").startswith("PROMO-"):
            break
        total += ws.cell(row, 9).value or 0
    assert round(total, 2) == REAL_TOTAL


def _promo_db(path, promo_costs):
    """Two overlapping promos plus a third in a later window; charges D1 (both) and D2 (third only)."""
    conn = sqlite3.connect(path)
    conn.executescript("""
        CREATE TABLE promotions (promo_id, sku, retailer, start_week, end_week, duration_weeks,
            discount_depth_pct, promo_type, promo_cost, funding_mechanism);
        CREATE TABLE deductions (deduction_id, retailer_id, retailer, amount, deduction_date, deduction_type);
        CREATE TABLE stores (store_id, retailer);
        CREATE TABLE scan_data (store_id, sku, week_ending, units_sold, dollars_sold);
        INSERT INTO stores VALUES (1, 'Conventional grocer');
        INSERT INTO deductions VALUES
            ('D1', 'RET-CONVENTIONAL', 'Conventional grocer', 100.0, '2024-01-20', 'promo_billback'),
            ('D2', 'RET-CONVENTIONAL', 'Conventional grocer', 40.0, '2024-08-01', 'promo_billback'),
            ('D3', 'RET-CONVENTIONAL', 'Conventional grocer', 7.0, '2020-01-01', 'promo_billback');
    """)
    for pid, start, end, cost in zip("ABC", ("2024-01-06", "2024-01-13", "2024-07-27"),
                                     ("2024-01-13", "2024-01-20", "2024-08-03"), promo_costs):
        conn.execute("INSERT INTO promotions VALUES (?, 'S', 'Conventional grocer', ?, ?, 2, 0.1, 't', ?, 'f')",
                     (pid, start, end, cost))
    for week in ("2023-12-30", "2024-01-06", "2024-01-13", "2024-01-20", "2024-07-20", "2024-07-27", "2024-08-03",
                 "2024-08-10"):  # a week after C, so C has POS data
        conn.execute("INSERT INTO scan_data VALUES (1, 'S', ?, 10, 20.0)", (week,))
    conn.commit()
    conn.row_factory = sqlite3.Row
    return conn


@pytest.mark.parametrize("costs, expected", [
    ((300.0, 100.0, 50.0), {"A": 75.0, "B": 25.0, "C": 40.0}),
    ((0.0, None, 50.0), {"A": 50.0, "B": 50.0, "C": 40.0}),  # no planned cost: split evenly
], ids=["by_planned_cost", "no_planned_cost"])
def test_charge_is_split_by_planned_cost_in_all_three_places(tmp_path, costs, expected):
    path = tmp_path / "promo.db"
    with contextlib.closing(_promo_db(path, costs)) as conn:
        assert _matched_costs(conn) == pytest.approx(expected)
        assert _performance_costs(conn) == pytest.approx(expected)
    workbook = {p["promo_id"]: p["actual_cost"] for p in tab_promo_efficacy._query_promo_data(path)["promos"]}
    assert workbook == pytest.approx(expected)
