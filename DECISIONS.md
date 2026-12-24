# Trade Spend Data Diagnostic — Decisions Log

Permanent record of choices that should survive session turnover.
If a decision is reversed, strike it through and add the replacement
below — don't delete.

---

## Format

Each entry:
- **Date** — when decided
- **Decision** — one sentence, imperative voice
- **Why** — the reasoning, including what was tried and rejected
- **Scope** — what this applies to (file, chunk, deliverable, or "global")
- **Do not** — explicit anti-instructions, if any

---

## Architecture & Pipeline

### 2026-05-09 — Adopt solo-dev workflow with /log, /wrap, /init slash commands
- **Why:** Project needs session continuity across multiple work sessions.
  The solo-dev workflow (from claude-solo-dev-workflow repo) provides
  structured handoff via five tracking files (CLAUDE.md, PLAN.md,
  HANDOFF.md, DECISIONS.md, FAILURES.md) and three slash commands
  (/log for mid-session entries, /wrap for end-of-session summaries,
  /init for new project scaffolding). Keeps context recoverable without
  relying on conversation history.
- **Scope:** Global — project process, all sessions
- **Do not:** Skip /wrap at end of session. The handoff log is what
  makes the next session productive immediately.

### 2026-05-09 — Use openpyxl for Excel workbook generation, not xlsxwriter
- **Why:** Brief specifies openpyxl. Both are viable — xlsxwriter is
  faster for write-only workbooks but openpyxl supports read/write,
  which matters if the workbook needs to be modified after generation.
  openpyxl also handles data validation and conditional formatting well.
  Decision may be revisited if openpyxl proves too slow for the 13-tab
  workbook.
- **Scope:** Excel workbook generation
- **Do not:** Use xlsxwriter unless openpyxl hits a blocking limitation.

### 2026-05-09 — Use SQLite as the project database, not PostgreSQL or DuckDB
- **Why:** Brief specifies SQLite. The dataset is small (~thousands of
  rows across all tables). SQLite is zero-config, ships with Python,
  and the .db file can live in the repo. No need for a server.
- **Scope:** Global
- **Do not:** Over-engineer the schema for a dataset this size.

### 2026-05-17 — Sync cinderhaven-data from cinderhaven-data-platform Postgres, not generate in place
- **Why:** The platform (Fly.io Postgres, dbt pipeline) is the authoritative
  data source. It grew to 50 SKUs (from 90), 13.5K deductions (from 3K),
  6K disputes, Shopify DTC data, distributor B as a full retail channel, and an
  extended scan window through 2027-01-02. Rather than rewriting 18
  generation scripts, we exported the platform's raw tables directly to
  SQLite. The generation scripts in cinderhaven-data are now stale — the
  exported .db is the source of truth until scripts are updated.
- **Scope:** cinderhaven-data submodule, data pipeline
- **Do not:** Switch the diagnostic project itself to Postgres. SQLite
  stays — it's portable, free, and works offline. The platform is the
  upstream; SQLite is the local format.

### 2026-05-17 — Reset master to SQLite after conflicting Postgres migration
- **Why:** A prior session migrated the diagnostic to Postgres (`stg_*` tables,
  psycopg2, `DATABASE_URL`). This contradicted the explicit decision to keep
  SQLite for portability. Master was reset to the SQLite-based worktree branch;
  writing artifacts recovered selectively. The Postgres code is preserved at
  `backup/master-before-reset` but is not the active architecture.
- **Scope:** Global — project architecture, all code paths
- **Do not:** Re-attempt a Postgres migration for this project. The platform is
  upstream; SQLite is the distribution format. If the data needs refreshing,
  re-export from platform to SQLite.

### 2026-05-17 — Remove Power BI from all projects
- **Why:** User decision. Power BI deliverables dropped across all
  Lailara projects. The powerbi/ directory and all references removed.
- **Scope:** Global — this project and all Lailara projects
- **Do not:** Reference Power BI work as a deliverable or next step.

### 2026-05-10 — Validate deliverables with a separate verification script, not inline assertions
- **Why:** `validate_workbook.py` reopens the generated .xlsx and checks it
  as a reader would — locked numbers, cross-tab consistency, tab structure,
  no formula errors. Separate from the build so validation runs against the
  actual output file, not in-memory state. Also serves as living documentation
  of acceptance criteria. Tolerances (±$2,000 on dollar amounts, ±2 on counts)
  handle DB rebuild nondeterminism.
- **Scope:** Workbook generation, future deliverables (dashboard, SQL queries)
- **Do not:** Embed validation in the build script. Keep build and verify as
  separate steps.

### 2026-05-10 — Use rapidfuzz, not fuzzywuzzy, for fuzzy matching
- **Why:** Faster, MIT-licensed (fuzzywuzzy is GPL), drop-in compatible API.
  No reason to use fuzzywuzzy unless rapidfuzz hits a blocking issue.
- **Scope:** requirements.txt, any fuzzy matching code
- **Do not:** Use fuzzywuzzy unless rapidfuzz has a specific incompatibility.

### 2026-05-09 — Consume cinderhaven-data via git submodule, do not duplicate data
- **Why:** cinderhaven-data is the single source of truth (21 tables,
  unified build pipeline). Three downstream repos consume it via
  submodule. Duplicating data creates drift. This project builds the
  database by running cinderhaven-data's build_db.py, then adds its
  own analysis/workbook layers on top.
- **Scope:** Global — project setup, CI, build scripts
- **Do not:** Copy data files or generation scripts into this repo.
  All data generation lives in cinderhaven-data.

### 2026-05-09 — Use two-bucket executive framing, not three-bucket
- **Why:** The 95% confidence investigation found that "off-invoice"
  is a funding mechanism, not a separate category — putting it in its
  own bucket double-counts. The promotions table's promo_cost sum
  ($20K) is too small to be a meaningful standalone bucket. The data
  supports two clean buckets:
  - Structural/planned trade: $3.0M (9.2%) — the negotiated rate-card
  - Operational waste: ~$977K (3.0%) — deductions beyond planned trade
  All-in: ~$3.98M (12.2%). CEO takeaway: "Your structural rate is
  competitive. ~$965K in operational waste is buried in the deductions."
- **Scope:** Executive summary tab, dashboard, walkthrough
- **Do not:** Use a three-bucket model unless the data is extended to
  support it. The detail tabs can break out deduction types and
  funding mechanisms — the executive summary stays two-bucket.

### 2026-05-09 — Audience is a hands-on CEO, not a controller
- **Why:** The immediate prospect's CEO likes Excel, vlookups, playing
  with data — but also wants quick answers. The workbook needs a
  dashboard/summary tab up front with the punchline, then detail tabs
  structured for self-service exploration. Both levels must work.
- **Scope:** Excel workbook tab ordering, README tab, summary tab design
- **Do not:** Bury the headline in tab 7. Lead with the answer.

### 2026-06-02 — Cinderhaven 5-line seed calibration targets
- **Why:** Original 3-line seed at VELOCITY_SCALE=1.21 produced $33M TTM — incompatible with "$25M brand" description. Trade rates were flat and unrealistically low (11.3% all-in). Designed from ground up for 5 lines at realistic CPG economics.
- **Scope:** All cinderhaven-data generation scripts, all downstream repos that consume the dataset, all website figures.
- **Key parameters:** VELOCITY_SCALE=0.66, AS=1.30/PS=1.10/SC=1.00/DG=0.90/SB=0.85, distributor A=40 doors, distributor B=25, trade rates per-channel (national mass retailer 18-25%, club retailer 15-20%, conventional grocer 16-22%, natural grocer 10-15%, regional natural grocer 12-16%, Regional 8-12%, distributor A 12-18%, distributor B 10-16%, DTC 0%).
- **Do not:** Change VELOCITY_SCALE or line multipliers without re-running the full pipeline and reporting all headline metrics. Do not propagate figures until sign-off.

---

## Data & Schema

### ~~2026-05-09 — Simulated data must hit specific target numbers from the brief~~
~~Original targets: 19.2% true trade rate, 16.8% deduction-only, ~$340K
off-invoice, $4.5M total trade, 42/38/20 category split.~~
**Superseded by 2026-05-09 entry below — verified numbers replace brief targets.**

### ~~2026-05-09 — Use verified numbers from unified cinderhaven-data build, not original brief targets~~
~~Verified numbers from v1 build: Revenue $27.5M, Structural 18.9%, Operational 7.2%, All-in 26.1%.~~
**Superseded 2026-06-05: v2 canonical reconciliation locked new baseline (see remittance-stub-parsing DECISIONS.md), then distressed scenario adopted for this diagnostic.**

### 2026-06-05 — Diagnostic consumes the distressed scenario dataset (not v2 baseline)

*[SUPERSEDED 2026-07-31: current pins $32,472,742 / 10.3% / 1.06%; dataset now 0 double-dips / $343,281 / 41.9%. The distressed key figures below ($977K waste, 3 double-dips, 20.9% recovery) no longer describe the shipped dataset — the 2026-06-30 regen and 2026-07-24 prod re-export replaced them.]*

- **Why:** The v2 canonical data ($480K/yr waste, 44% recovery, 0 vague, 0 double-dips) makes the diagnostic's exposé narrative impossible — the baseline is too clean. Rather than re-baselining all 11+ portfolio pieces, a named distressed scenario generates an alternate deduction layer consumed only by this diagnostic. Baseline tables (revenue, structural trade, chargebacks) are unchanged.
- **Scope:** All deliverables in this repo — workbook, walkthrough, EXECUTIVE_MEMO, DEFENSIBILITY, SQL queries
- **Key figures (distressed):**
  - Trailing-52w scan revenue: $32.5M (unchanged)
  - Structural trade: $3.0M / 9.2% (unchanged)
  - Operational waste: ~$977K trailing-365 (~$965K/yr), 3.0% of scan revenue
  - Vague: 318 trailing-365 / $417K (43% of waste), 33% no-PO
  - Double-dips: 3 / $19,062
  - Ghost promos: 3,258 / $361K
  - Disputes: 5,395 filed, $232K recovered, 20.9% recovery
- **Narrative pivot:** Rate-gap framing is dead (v2 all-in ~12.2% is under any budget). Story is now waste-magnitude: "the money isn't in a bloated rate; it's in the noise no one has time to fight."
- **Do not:** Use $1.13M, 20.4%, 3.8-point gap, 18.6% recovery, 405 ghost promos, 3,581 disputes, or any rate-gap framing. All are dead.

### 2026-05-09 — Build realistic quirks into simulated data sources
- **Why:** The credibility of the diagnostic depends on the data looking
  like what a controller actually deals with — inconsistent naming
  ("WFM" vs. "Whole Foods"), missing reason codes, date format
  mismatches, deduction dates lagging promo dates by 30–90 days. Clean
  data would make the matching trivial and the diagnostic pointless.
- **Scope:** All data generation scripts
- **Do not:** Make the quirks so extreme that matching becomes impossible.
  Target: ~68% clean match, ~23% internal inconsistency rate.

---

### 2026-11-11 — The conventional grocer and the regional natural grocer use their own trade-rate columns; structural trade equals canon
- **Decision:** `CHANNEL_RATE_COLS` (workbook), the regression test's copy, and both SQL variants (`structural_trade_amount.sql`, `all_in_trade_rate.sql`) map the conventional grocer and the regional natural grocer to their own `trade_spend_pct_*` columns. Only Regional Group, which has no column, uses the regional rate. Structural trade is $3,177,051 (9.8%), equal to canonical `trade.structural_annual.trailing_52w` ($3,177,050.51). All-in is 10.9% ($3,520,331). Waste is unchanged at $343,281, so the 1.1-point finding is unchanged.
- **Why:** The map predated the conventional grocer's column, so the conventional grocer ($6.6M of scan revenue) was billed at the 7.0% regional rate instead of its 10.0% contract, understating structural trade by $199,096. The repo printed three different structural figures ($2,992,224 / $2,977,954 / $2,914,207). DEFENSIBILITY already argued a retailer with its own negotiated rate should not be averaged into regional; that argument now applies to every such retailer. Closes lailara-website PLAN "P2 trade-spend figures: fix conventional and regional natural grocer rate gap".
- **Do not:** Add a retailer to `stores` without mapping its rate column ~~in all four places (`workbook/queries.py`, `tests/test_canonical_regression.py`, both SQL files)~~ (wrong: there are six; see 2026-12-03 below). Kroger gross margin still uses the regional wholesale column because `sku_costs` has no `wholesale_kroger`; that is a separate, open gap.

### 2026-12-03 — Six places map a retailer to a trade rate, not four
- **Decision:** Every place that maps a retailer to a trade rate gives Kroger and Sprouts their own rates. The six: `workbook/queries.py`, `tests/test_canonical_regression.py`, `sql/trade_rate/structural_trade_amount.sql`, `sql/trade_rate/all_in_trade_rate.sql`, `sql/trade_rate/channel_trade_rates.sql` (fixed 2026-12-03), `sql/retailer/net_net_margin.sql` (fixed 2026-12-03).
- **Why:** The 2026-11-11 fix covered four and said that was all. The workbook does not read the two missed files, so its figures are unaffected. Replaces the "all four places" line in the 2026-11-11 entry.
- **Do not:** Add a retailer to `stores` without mapping its rate column in all six. `tests/test_rate_mapping.py` runs all six; add the new retailer to its `EXPECTED` table.

### 2026-12-03 — The standalone SQL must return the workbook's figures
- **Decision:** `net_net_margin.sql`, `gross_margin_by_channel.sql`, `matched_promo_deductions.sql` and `promo_performance.sql` use the workbook's joins, wholesale columns and net-net formula. Promo billback is shown but not subtracted, as in canon. `tests/test_sql_matches_workbook.py` compares them.
- **Why:** The SQL had drifted from the workbook, and a join on a made-up ID (`walmart`, but the data says `RET-WALMART`) matched nothing.
- **Do not:** Build a retailer ID from a name. Join through `retailers`, or on the retailer name.

### 2026-12-03 — Each promo charge counts once, split by planned cost (owner ruling)
- **Decision:** A charge that fits several promotions is split across them in proportion to planned cost; a charge that fits one goes to it in full. If none has a planned cost, it is split evenly. Same in the workbook, `matched_promo_deductions.sql` and `promo_performance.sql`. `tests/test_promo_allocation.py` pins the total at $95,026.99.
- **Why:** Adding one charge in full to several promotions turned $95,027 into $332,390. Rejected: giving the charge to the closest promotion by date, because a one-day difference would decide.
- **Do not:** Join deductions to promotions and sum the amount without splitting it.

### 2026-12-04 — promo_performance.sql uses the workbook's weeks (owner ruling)
- **Decision:** The query snaps start and end to the nearest scan week (a tie goes to the later week), counts a missing week as 0 units, takes the baseline from the `:window` weeks before start, caps the during period at 12 weeks, and gives an ROI only where the workbook's POS-data test passes. `tests/test_promo_roi_matches_workbook.py` evaluates the workbook's own Tab 3 formulas and requires the same ROI for every promotion at windows 1, 4 and 12.
- **Why:** The workbook is what people read. The two agreed on cost but gave different returns for 110 of 118 shared promotions.
- **Do not:** Change how either one picks weeks without changing the other; the test will fail.

### 2026-12-16 — Warehouse waste covers the same days as the revenue it divides
- **Decision:** In `warehouse_adapter.run`, with fewer than 52 scan weeks, waste counts deductions dated after the day before the oldest scan week begins (`oldest - 7 days`) through the last week end. With 52 or more weeks the cutoff stays at 365 days.
- **Why:** The 2026-08-06 fix clamped only the label. A client with 10 weeks of scans had a year of deductions divided by 10 weeks of revenue, and the label said "trailing 63d". Flagged by the 2026-09-23 audit. A first fix used `n_weeks x 7`; code review showed a missing week shrinks that below the calendar span, so the cutoff is taken from the oldest week. Rejected: changing the 52-week path; it is a day wider than the 364-day revenue span, but canon and `test_canonical_regression.py` pin trailing-365, so the demo figure does not move. Made under the fork policy (reversible engineering call); flagged for the owner's review.
- **Scope:** `warehouse_adapter.py` waste block only. The workbook and SQL use the canonical trailing-365 window and were not touched.
- **Do not:** In `warehouse_adapter.run`, compute the waste cutoff from anything other than `oldest` and `max_ts`, the same two values that bound the revenue window. Tests: `test_short_span_waste_uses_the_revenue_weeks`, `test_short_span_with_a_missing_week_covers_the_full_calendar_span`, `test_full_year_labels_stay_52_weeks_and_365d`.

### 2026-12-16 — Docs say the database is not in git; how a fresh clone gets it is the owner's call
- **Decision:** README, CUSTOMIZATION, walkthrough and sql/README now say the SQLite database is gitignored, comes from the platform snapshot (`extract_from_postgres.py` + `fixup_extracted_db.py`), and that the vendored generator's output does not build the workbook (no `trade_spend_pct_sprouts` column; checked by a scratch rebuild 2026-12-16).
- **Why:** The Quick start still told readers to `--recurse-submodules`, two months after the submodule was retired. Safe default taken: no database committed, vendored generator not edited. Whether to publish the snapshot (Git LFS, release asset) or fix the generator is logged under Needs you.
- **Scope:** Docs only.

### 2026-12-16 — client-mode.yml copy: comments fixed here, install URL left alone
- **Decision:** Fixed the v0.2.1 comment (the pin is v0.2.2) and the empty-token hint (it told the reader to set a repo-level secret; fleet secrets are org-level). Left the `MsShawnP/lailara-engagement` install URL unchanged.
- **Why:** Comment-only edits cannot break CI. Changing the URL could, and the source of this file is engagement-template, where the real fix belongs.
- **Scope:** `.github/workflows/client-mode.yml`.

## Visualization

### 2026-05-10 — Automate DAX measure injection via pbi-tools, keep visual layout manual
- **Why:** The dashboard has 49 measures — entering them by hand is
  tedious and error-prone. pbi-tools can extract a .pbix into a folder
  structure, inject measure JSON files, and recompile. This automates
  the data model layer. Visual layout (positioning, slicers, formatting)
  cannot be reliably automated via pbi-tools — the report page JSON
  is undocumented and brittle. Honest split: measures automated,
  visuals manual.
- **Scope:** Power BI dashboard build workflow
- **Do not:** Attempt to generate visual layout JSON via pbi-tools.
  If pbi-tools is unavailable, measures can be created manually using
  `DAX_MEASURES.md` formulas.

---

## Output Formats

### 2026-05-09 — Excel workbook uses color-coded tabs: blue for input, green for output, gray for reference
- **Why:** Brief specifies clear input/output/reference tab separation.
  Color-coding is the fastest visual signal for a controller opening
  the workbook cold. Standard convention in financial workbooks.
- **Scope:** Excel workbook
- **Do not:** Use decorative colors or brand colors. Function over
  aesthetics.

### 2026-05-09 — Promo ROI uses simple pre/during/post methodology, not baseline modeling
- **Why:** Brief explicitly scopes this. Baseline modeling (seasonality
  adjustment, causal inference) is engagement-level work. Simple
  comparison with a stated assumption is sufficient for the portfolio
  piece and honest about its limitations.
- **Scope:** Promo ROI calculator tab and any ROI-related analysis
- **Do not:** Build sophisticated baseline models. Acknowledge the
  limitation in the documentation.

### 2026-05-11 — Workbook is a data tool, not a dashboard. No openpyxl charts.
- **Why:** openpyxl charts are basic and send mixed signals next to
  controller-grade data. Power BI handles visualization. The workbook
  handles exploration — Excel Tables (pivot-ready), interactive input
  cells, named ranges. A CEO who right-clicks and gets "Summarize with
  PivotTable" trusts the tool.
- **Scope:** Excel workbook generation, all tabs
- **Do not:** Add openpyxl chart objects back. The one visual element
  is the in-cell data bar waterfall on Tab 1.

### 2026-11-05: Workbook cells show trade-partner labels, not real names
- **Decision:** Write every retailer/distributor name or ID into a cell
  through `workbook/labels.py`, which reads the vendored
  `reference/retailer_display_labels.json`.
- **Why:** Owner rule 2026-11-05 (lailara-website DECISIONS): a
  Cinderhaven dollar figure never shares a row with a real partner name.
  The workbook is served publicly at `/tools/trade-spend-diagnostic.xlsx`
  and failed the gate with 128 violations. The Code Crosswalk tab carries
  no dollar figures, but its synthetic codes join 1:1 to the Ledger rows,
  so a real name there would de-anonymize every ledger dollar; it is
  relabeled too and sorted by label so the real names' order does not
  leak. `RET-REGIONAL` displays as "Regional Group" (label equals name).
  Queries, IDs, data keys and computations keep the real names.
- **Scope:** Every cell that shows a partner: Retailer Risk (P&L,
  concentration, what-if tables), Promo Efficacy (promo table, ghost
  promos), Leak Diagnostic (double-dip alert), Deduction Ledger (Retailer
  and Remittance Desc columns), Deduction Code Crosswalk (Retailer column
  and sort), Methodology (GM example sentence).
- **Do not:** Write `retailer`, `retailer_id`, `r["name"]`, or a
  hardcoded partner name into a cell, comment, sheet title, or table
  without `display_name()` / `relabel_text()`. Gate the dumped workbook
  with `scripts/check_retailer_labels.py` before publishing.

### 2026-12-16 — Postgres password comes from libpq, not POSTGRES_PASSWORD

- **Why:** An earlier history scrub left `scripts/extract_from_postgres.py` demanding POSTGRES_PASSWORD and never using it. Two fleet repos already settled the shape: channel-profitability-analysis (DECISIONS 2026-12-11, passing POSTGRES_PASSWORD is the owner's call, still open) and product-data-health-audit (libpq only). Owner chose libpq here on 2026-12-16.
- **Scope:** `scripts/extract_from_postgres.py` (`has_credentials`, checked inside `extract()` so the module imports cleanly); tests/test_prod_guard_wiring.py.
- **Do not:** read POSTGRES_PASSWORD or put a password in the fallback URL. Set PGPASSWORD, a pgpass file, or DATABASE_URL. The prod guard still runs before any connect.

---

## Writing & Voice

[No entries yet — will be populated when walkthrough arc begins]

---

## Reversed / Superseded

When a decision is overturned:
1. Strike through the original entry above (don't delete)
2. Add a new entry below with the replacement decision
3. Note the link in both directions

This preserves the history of why something is the way it is.

- 2026-12-16: the 2026-05-09 entry "Consume cinderhaven-data via git submodule" is superseded. The submodule was retired 2026-07-14 (commit 70d234b); `cinderhaven-data/` is now a vendored copy and its database is not in git.

## 2026-12-18 — The public snapshot carries role labels, never real company names

- **Decision (owner):** no real company name sits beside Cinderhaven data in the download. The first release (`snapshot-2026-11-05`) was withdrawn the day it went up.
- **What changed in the file:** retailer names, retailer IDs, store IDs, portal names and addresses, remittance text, carriers, auditors, and the `sku_costs` column headings for retailers and distributors. Every number is identical, row for row.
- **How:** `scripts/relabel_snapshot.py` runs after `fixup_extracted_db.py`. Retailer labels come from `reference/retailer_display_labels.json`. It stops on a retailer or carrier it has no label for.
- **Code follows the file:** `workbook/`, `sql/` and the tests use the labels and the new IDs (`RET-MASS`, `RET-CLUB`, `RET-NATURAL`, `RET-CONVENTIONAL`, `RET-REGNATURAL`). A database exported before this date must go through the script first.
- **Checked:** 59 of 59 workbook checks. Of 117,713 workbook cells, two differ from the build on the old file: a rounding digit in the 17th decimal, and the printed file size.
- **Do not:** upload a snapshot that has not been through `relabel_snapshot.py`. `tests/test_public_names.py` checks the file and the workbook.

---

## 2026-12-18 — No real partner name beside any Cinderhaven figure in the docs

- **Decision:** Every document and code comment in this repo, `cinderhaven-data/` included, uses the role label when the sentence or table row carries a Cinderhaven figure of any kind: dollars, rates, store counts or SKU counts. Only names changed; no number did.
- **Why:** This repo is public. One line put a conventional grocer's real name beside its scan revenue, and the checker reads dollar figures only, so rates and counts got past it. Owner ruling, 2026-12-18.
- **Left with real names:** a partner's own published fees and codes (`cinderhaven-data/research/`, the Walmart and UNFI fine schedules); sentences with no Cinderhaven figure; keys and seed rows inside the archived generator scripts (removed later the same day, see the next entry); `reference/canonical_values.json` and `reference/supersedes.txt`, which are vendored from the platform and hold the retired phrases the drift gate looks for.
- **Do not:** edit a generator key to a label one file at a time; the scripts join on it.

## 2026-12-18 — The old generator scripts are removed from this repo

- **Decision (owner):** `cinderhaven-data/scripts/` (25 files) is deleted. The data comes from the published snapshot database.
- **Why:** The scripts used real company names as data keys beside Cinderhaven prices and rates, and they built an older dataset the workbook cannot read.
- **What used them:** only a fallback in `scripts/build_db.py`, which `build_workbook.py` took when the database was missing and which always ended in a failed build. It is gone; the build now stops and says to download the snapshot. No test or CI job used the scripts.
- **Kept:** `reference/canonical_values.json` and `reference/supersedes.txt`, which the drift gate needs. Git history still holds the scripts.
- **Do not:** add a step that generates the database here.

---

## 2026-12-24 — Trade is never counted twice (Claude, for owner review)

**Decision:** The methodology tab says billbacks are a part of trade, never added to it.

**Why:** In the rebuilt world a promo billback is one part of its payment's trade allowance (platform U11, ruling 20261223-2316), so adding the two counts trade twice.

**Scope:** Wording in `workbook/tab_methodology.py` only. Every waste and all-in query already left `promo_billback` out, so nothing here added it twice. The double-dip rule (billed twice) and the ghost rule (no promotion) still name wrong claims only. The committed workbook gets the new wording at its next build.
