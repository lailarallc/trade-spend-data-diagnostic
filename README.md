# Trade Spend Diagnostic — finding the $343K of retailer operational waste hiding in Cinderhaven's deductions

A trade spend diagnostic for a mid-market natural/specialty CPG company.
Cinderhaven's structural trade rate (9.83% of retailer scan revenue, $3,177,051 on
$32,323,139.62 trailing-52-week — canonical `revenue.retail_scan.cy2025`,
verified against production 2026-07-29) is the negotiated, budgeted cost of doing business.
Canon puts operational waste at 1.17% and all-in trade at 11.00%. The
problem is operational. The diagnostic classifies the retailer part of the
waste over the last 12 months: $343,281 in avoidable deductions, spread
almost evenly across eight categories — six of them between $49K and $54K
each, so no single fix exists — that nobody classifies or verifies before
the filing window closes. On that one basis, retailers over the last 12
months, all-in trade is 10.9% of revenue; the 1.1-point delta above the
structural rate is where the recoverable money lives.

> **Two waste figures, two names (owner, 2026-11-17).** *Operational waste —
> retailers, last 12 months:* $343,281, 1.06% (canon `trade.op_waste_retailer`),
> which this diagnostic computes. *Operational waste — all partners, 3-year
> annual average:* $379,559, 1.17% (canon `trade.op_waste_annual`). The bridge:
> retailers' 3-year annual average, $324,533 (`trade.op_waste_retailer_3yr_avg`),
> in place of their last 12 months, plus distributors' 3-year annual average,
> $55,026 (`trade.op_waste_distributor_3yr_avg`), = $379,559. Canon's 11.00%
> all-in adds the second figure to the six-retailer, 52-week structural figure:
> two bases. The regen's relock rebuilds it on one. Structural covers 52 scan
> weeks (364 days); the retailer waste window is 365 days, one day longer.

## What it does

The diagnostic quantifies the waste, classifies every deduction into a
defensible taxonomy, identifies which waste is addressable, and provides a
retailer-by-retailer P&L showing where the margin erosion concentrates.
It ships as four deliverables:

- **Excel workbook** — a 7-tab diagnostic built from a trailing-365-day
  dataset. Tab 1 leads with the finding and a recovery model. Tabs 2-4
  break down waste by category, promo ROI, and retailer risk (with channel
  rollup). Tab 5 is the full deduction ledger; tabs 6-7 are reference.
  Interactive inputs: adjustable recovery rate, promo comparison window,
  per-retailer what-if trade rates.
- **Executive memo** ([`EXECUTIVE_MEMO.md`](EXECUTIVE_MEMO.md)) — one-page
  condensation: the finding, where the money goes, what to do Monday morning.
- **Defensibility log** ([`DEFENSIBILITY.md`](DEFENSIBILITY.md)) —
  classification rules and rebuttal text for every deduction bucket.
  Pre-empts the "your consultant doesn't understand our business" pushback.
- **SQL query library** — 25 standalone queries answering specific diagnostic
  questions, from total revenue to ghost promo identification, for anyone who
  wants the data without opening Excel. See [`sql/README.md`](sql/README.md).

For the full methodology, findings narrative, and a tour of each deliverable,
read the [walkthrough](walkthrough.md).

## Why it matters

CPG companies in the $15M-$30M band are big enough to sell through four or
five retail channels — each with its own deduction mechanics and code
taxonomies — but too small to justify $50K+/year trade promotion management
software. So the controller reconciles trade spend in Excel, and the
unplanned cost (compliance fines, short-ship charges, pricing errors,
spoilage claims) arrives as remittance line items no one has time to classify or
dispute before the filing window closes. The result: companies know what they
*planned* to spend on trade, not what they actually lost. This diagnostic
makes the loss measurable — here, 1.1% of scan revenue that appeared in no
report until the infrastructure to calculate it was built.

## Quick start

```bash
git clone <repo-url>
cd trade-spend-data-diagnostic
pip install -r requirements.txt
curl -L --create-dirs -o cinderhaven-data/data/cinderhaven_product_master.db https://github.com/lailarallc/trade-spend-data-diagnostic/releases/download/snapshot-2026-11-05-labels/cinderhaven_product_master.db
python build_workbook.py        # writes output/trade_spend_diagnostic.xlsx
python validate_workbook.py     # acceptance suite (59 checks)
```

The data comes from the published snapshot database; this repo does not
generate it. The SQLite file is not in git (about 100 MB, all synthetic). It is a
download on the repo's
[snapshot-2026-11-05-labels release](https://github.com/lailarallc/trade-spend-data-diagnostic/releases/tag/snapshot-2026-11-05-labels);
its SHA-256 is `3cda1e222d89d092dc2b9b29bff23644e054ed1044f4c133971d6bb100af0a5f`. `build_workbook.py` needs
it at `cinderhaven-data/data/cinderhaven_product_master.db`. The pinned
figures come from a snapshot extracted from the Cinderhaven platform with
`scripts/extract_from_postgres.py`, patched by
`scripts/fixup_extracted_db.py` and relabelled by
`scripts/relabel_snapshot.py`, which replaces every trade partner, carrier and
auditor name with a role label. `cinderhaven-data/` holds the dataset's
docs and research notes. On a clone with no database, `build_workbook.py` stops
and says to download the snapshot first.

`build_workbook.py` accepts `-o/--output` to change the destination path.
Individual SQL queries run directly against the database:

```bash
sqlite3 cinderhaven-data/data/cinderhaven_product_master.db < sql/trade_rate/total_revenue.sql
```

## Tech stack

Python 3.10+, openpyxl, pandas, rapidfuzz, SQLite. No services, no cloud
dependencies — everything runs locally against the SQLite snapshot.

## Data contract

Cinderhaven canonical platform data: 50 SKUs across 5 product lines (Artisan
Sauces, Pantry Staples, Specialty Condiments, Dried Goods, Snack Bites),
6 contracted retailers (a national mass retailer, a club retailer, a natural
grocer, a regional natural grocer, a conventional grocer, Regional Group), 3
distributors (A, B, C) + 1 DTC channel (Shopify). Source: `CINDERHAVEN_CANONICAL.md` in `cinderhaven-data-platform`.

This diagnostic consumes a SQLite snapshot — baseline revenue,
structural trade, and chargebacks unchanged from canonical, with regenerated
deduction and dispute layers (8 deduction categories, 5,247 disputes, no
vague-deduction or double-dip layer). `cinderhaven-data/README.md` documents the
snapshot table by table. The validated figure pins live in
`validate_workbook.py`.

## Project structure

```
EXECUTIVE_MEMO.md           One-page CEO summary
DEFENSIBILITY.md            Deduction classification rules + rebuttals
walkthrough.md              Full methodology and findings narrative
build_workbook.py           Generates the 7-tab diagnostic workbook
validate_workbook.py        Acceptance test suite (59 checks)
workbook/                   Workbook generation modules (one per tab)
sql/                        25 standalone diagnostic queries
scripts/                    Database locate/extract helpers
cinderhaven-data/           Dataset docs + research notes (database not in git)
output/                     Generated workbook
requirements.txt            Python dependencies
```

## License

MIT. See [LICENSE](LICENSE).

## Contact

Shawn P — msshawnp@gmail.com

---
Built by [Lailara LLC](https://lailarallc.com): data operations, data and process hygiene, and business intelligence.
