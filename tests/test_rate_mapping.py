"""Every place that maps a retailer to a trade rate must use that retailer's own column.

The 2026-11-11 fix covered four of six places. This one test runs all six against
an in-memory database where each rate column holds a different value, so reading
the wrong column (or falling through to regional) cannot pass. Needs no baked DB.
"""

import sqlite3
from pathlib import Path

import pytest

from tests import test_canonical_regression as regression
from workbook import queries

SQL = Path(__file__).resolve().parent.parent / "sql"

# Only Regional Group has no column of its own.
EXPECTED = {
    "National mass retailer": ("mass", 0.01),
    "Club retailer": ("club", 0.02),
    "Natural grocer": ("natural", 0.03),
    "Regional natural grocer": ("regnatural", 0.04),
    "Conventional grocer": ("conventional", 0.05),
    "Distributor A": ("distributor_a", 0.06),
    "DTC": ("dtc", 0.07),
    "Distributor B": ("distributor_b", 0.08),
    "Regional Group": ("regional", 0.09),
}
WEEK = "2025-12-27"
REVENUE = 1000.0
PARAMS = {"oldest_week": WEEK, "max_scan": WEEK}
GROSS_MARGIN = 0.5


def _db(retailer):
    """One retailer selling $1,000; wholesale 2.0 and COGS 1.0 everywhere (GM 50%)."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    cols = {"cogs_per_unit": 1.0}
    for col, rate in EXPECTED.values():
        cols[f"trade_spend_pct_{col}"] = rate
        cols[f"wholesale_{col}"] = 2.0
    conn.execute(f"CREATE TABLE sku_costs ({', '.join(cols)})")
    conn.execute(f"INSERT INTO sku_costs VALUES ({', '.join('?' * len(cols))})", list(cols.values()))
    conn.execute("CREATE TABLE stores (store_id, retailer)")
    conn.execute("INSERT INTO stores VALUES (1, ?)", (retailer,))
    conn.execute("CREATE TABLE scan_data (store_id, week_ending, dollars_sold)")
    conn.execute("INSERT INTO scan_data VALUES (1, ?, ?)", (WEEK, REVENUE))
    conn.execute("CREATE TABLE retailers (retailer_id, name)")
    conn.execute("CREATE TABLE deductions (retailer_id, amount, deduction_date, deduction_type)")
    return conn


def _row(conn, path):
    return conn.execute((SQL / path).read_text(encoding="utf-8"), PARAMS).fetchone()


def _workbook_queries(conn, retailer):
    rates, regional = queries.fetch_channel_rates(conn)
    return [rates.get(retailer, regional)]


def _regression_test_copy(conn, retailer):
    return [regression._compute_structural_trade(conn, WEEK) / REVENUE]


def _structural_trade_amount(conn, retailer):
    row = _row(conn, "trade_rate/structural_trade_amount.sql")
    return [row["trade_rate"], row["structural_trade_dollars"] / REVENUE]


def _all_in_trade_rate(conn, retailer):
    return [_row(conn, "trade_rate/all_in_trade_rate.sql")["structural_trade"] / REVENUE]


def _channel_trade_rates(conn, retailer):
    row = _row(conn, "trade_rate/channel_trade_rates.sql")
    return [row[f"rate_{EXPECTED[retailer][0]}"]]


def _net_net_margin(conn, retailer):
    # Three separate CASE blocks; no deductions here, so each reduces to the rate.
    row = _row(conn, "retailer/net_net_margin.sql")
    return [
        row["structural_rate_pct"] / 100,
        GROSS_MARGIN - row["after_structural_pct"] / 100,
        GROSS_MARGIN - row["net_net_margin_pct"] / 100,
    ]


@pytest.mark.parametrize("retailer", EXPECTED)
@pytest.mark.parametrize("place", [
    _workbook_queries,
    _regression_test_copy,
    _structural_trade_amount,
    _all_in_trade_rate,
    _channel_trade_rates,
    _net_net_margin,
], ids=lambda f: f.__name__.lstrip("_"))
def test_each_place_uses_the_retailers_own_rate(place, retailer):
    for rate in place(_db(retailer), retailer):
        assert rate == pytest.approx(EXPECTED[retailer][1], abs=1e-9)
