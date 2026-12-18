"""The standalone SQL must return the workbook's figures, on the baked database."""

import contextlib
import sqlite3
from pathlib import Path

import pytest

from workbook.queries import fetch_gross_margins, get_trailing_bounds
from workbook.tab_promo_efficacy import _query_promo_data
from workbook.tab_retailer_risk import _query_retailer_data

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "cinderhaven-data" / "data" / "cinderhaven_product_master.db"

pytestmark = pytest.mark.skipif(not DB.exists(), reason="baked database not present")


@pytest.fixture(scope="module")
def conn():
    with contextlib.closing(sqlite3.connect(f"file:{DB}?mode=ro", uri=True)) as c:
        c.row_factory = sqlite3.Row
        yield c


def _rows(conn, path):
    oldest, newest = get_trailing_bounds(conn)
    params = {"oldest_week": oldest, "max_scan": newest, "window": 4}
    return conn.execute((ROOT / "sql" / path).read_text(encoding="utf-8"), params).fetchall()


def test_net_net_margin_matches_retailer_risk(conn):
    expected = {r["name"]: r for r in _query_retailer_data(DB)["retailers"] if r["revenue"]}
    rows = _rows(conn, "retailer/net_net_margin.sql")
    assert {r["retailer"] for r in rows} == set(expected)
    for r in rows:
        e = expected[r["retailer"]]
        for col, value in [
            ("gross_margin_pct", e["gross_margin"]),
            ("structural_rate_pct", e["structural_rate"]),
            ("op_ded_rate_pct", e["op_ded_rate"]),
            ("pb_ded_rate_pct", e["pb_deductions"] / e["revenue"]),
            ("net_net_margin_pct", e["net_net_margin"]),
        ]:
            assert r[col] == pytest.approx(value * 100, abs=0.051), (r["retailer"], col)


def test_gross_margin_by_channel_matches_workbook(conn):
    expected = fetch_gross_margins(conn)
    rows = {r["channel"]: r["gross_margin_pct"] for r in _rows(conn, "retailer/gross_margin_by_channel.sql")}
    assert set(rows) == set(expected)
    for channel, pct in rows.items():
        assert pct == pytest.approx(expected[channel] * 100, abs=0.051), channel


def test_distributor_b_net_net_uses_its_own_wholesale_column():
    # Distributor B has no scan revenue in the baked data, so the comparison above cannot reach it.
    sql = (ROOT / "sql/retailer/net_net_margin.sql").read_text(encoding="utf-8")
    assert "wholesale_distributor_b" in sql.split("SELECT 'Distributor B'")[1].split("UNION ALL")[0]


def test_promo_costs_match_promo_efficacy(conn):
    expected = {
        (p["promo_id"], p["sku"], p["retailer"]): p["actual_cost"]
        for p in _query_promo_data(DB)["promos"]
    }
    matched = {k: v for k, v in expected.items() if v is not None}
    rows = {(r["promo_id"], r["sku"], r["retailer"]): r["actual_cost"]
            for r in _rows(conn, "promo_roi/matched_promo_deductions.sql")}
    assert matched and rows == pytest.approx(matched)
    performance = _rows(conn, "promo_roi/promo_performance.sql")
    assert performance
    for r in performance:
        e = expected[(r["promo_id"], r["sku"], r["retailer"])]
        assert r["actual_cost"] == (pytest.approx(e) if e is not None else None)
        assert r["cost_source"] == ("planned" if e is None else "actual")
