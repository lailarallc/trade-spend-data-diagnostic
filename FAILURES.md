# Failures & Lessons Learned

<!-- Entries are appended by /log when something fails or is abandoned. -->
<!-- Format: ## [YYYY-MM-DD] What Failed -->

## [2026-05-10] Submodule build_db.py fails — missing deduction pipeline scripts
**What happened:** Running `python cinderhaven-data/scripts/build_db.py`
built the first 8 tables (scan_data, product_master, sku_costs, etc.) but
crashed at step 9 (`07_seed_deduction_tables.py`) because the deduction
pipeline scripts (07 through 15) and SQL seeds (`seed_deduction_schema.sql`,
`seed_deduction_static.sql`) were never pushed to the GitHub repo. The
local active copy at `C:\Users\mssha\projects\active\cinderhaven-data` has
all scripts, but the remote only has the base pipeline.
**Why it failed:** The deduction pipeline was merged into cinderhaven-data
locally during the 2026-05-09 session but the changes were committed
locally without being pushed to GitHub. The submodule clone pulls from
the remote, which is behind.
**What we learned:** Always verify that submodule changes are pushed to
the remote before depending on them in downstream repos. The build script
should handle partial builds gracefully.
**Action items:**
- Push the deduction pipeline scripts from the active cinderhaven-data
  repo to GitHub (separate task, not blocking workbook)
- The `scripts/build_db.py` fallback (copy pre-built DB) works for now

## [2026-05-17] Merge failed — master had silently migrated to Postgres
**What happened:** Attempted `git merge` of worktree branch (SQLite, updated numbers) into master. Got 100+ conflicts: every SQL query used different table names (`disputes` vs `stg_disputes`), different parameter markers (`?` vs `%s`), and different connection methods. Master had fully migrated to Postgres in a prior session (commits `4b97729` and `e22acfb`) despite DECISIONS.md explicitly stating "SQLite stays."
**Why it failed:** Two sessions made contradicting architectural choices without checking the decision log. The Postgres session didn't read or update DECISIONS.md before migrating. No guard existed to prevent architectural drift between concurrent worktrees/sessions.
**What we learned:** Before making architectural changes, always check DECISIONS.md for existing rulings. The decision log exists precisely to prevent this — but only works if every session reads it first. Worktrees that diverge significantly from main should be merged early or abandoned, not left to accumulate drift.
**Resolution:** Reset master to the SQLite branch (the user-approved architecture), preserved old master as `backup/master-before-reset`, selectively recovered writing artifacts. The reset approach was faster and safer than resolving 100+ conflicts across incompatible architectures.

## [2026-06-02] P2 ALTER TABLE fix was throwaway — full recalibration replaced it
**What happened:** Added the conventional and regional natural grocers' columns to the live database via ALTER TABLE + UPDATE, rebuilt the workbook, and reported "corrected" figures. Then the user requested a full seed recalibration, which ran build_db.py --force and regenerated the entire database from scratch — discarding the ALTER TABLE changes.
**Why it failed:** Treated P2 as an incremental fix (add two columns) when the underlying problem was structural (3-line seed producing $33M, flat unrealistic trade rates). The incremental fix was correct in isolation but was immediately superseded by the larger scope.
**What we learned:** Before patching a dataset, ask whether the dataset itself is about to be regenerated. If a recalibration is on the horizon, skip the incremental fix and go straight to the redesign. The ~15 minutes spent on ALTER TABLE + workbook rebuild + reporting was wasted.

## [2026-06-02] build_db.py --force destroyed the 5-line product_master
**What happened:** Ran `build_db.py --force` expecting it to regenerate all 5 product lines. It deleted the existing DB and re-seeded from `seed_product_master.sql`, which only had 3 product lines (AS=22, SC=16, PS=12). Dried Goods and Snack Bites disappeared. The first build produced $22.4M revenue from only 3 lines.
**Why it failed:** The 5-line product master came from the platform Postgres database, not the seed SQL. The seed SQL was never updated when the 5th line was added. Running --force from the seed SQL reverted to the 3-line version.
**What we learned:** Before running a destructive regeneration (--force), verify the seed files match the expected state. Specifically: check that seed_product_master.sql has the right product line count and SKU distribution. The seed SQL is the source of truth for build_db.py, not the previously-generated DB.
**Resolution:** Updated seed_product_master.sql with DG/SB product definitions (UPDATE statements for 20 reassigned SKUs) and broadened active_retailers. Took one extra build cycle to discover and fix.

## [2026-07-24] flyctl proxy: localhost resolves to IPv6, auth fails
**What happened:** Ran `extract_from_postgres.py` with the correct password from the cinderhaven-data-platform `.env`. Connection failed with "password authentication failed for user postgres." Also tried OPERATOR_PASSWORD and SU_PASSWORD with `postgres`, `operator`, and `flypgadmin` users — all failed.
**Why it failed:** `localhost` resolved to `::1` (IPv6) but the flyctl proxy only listens on IPv4 `127.0.0.1`. The password was correct the entire time; the error message was misleading (said "password auth failed" when it was really a transport issue).
**What we learned:** When connecting through flyctl proxy, always use `127.0.0.1` explicitly, not `localhost`. The Postgres error message for IPv6 connection failures is misleading — it reports auth failure, not connection refusal. Read the parenthetical in the error: "localhost (::1)" is the tell.
**Resolution:** Set `DATABASE_URL` with `127.0.0.1` instead of `localhost`. Original .env password worked immediately.

## [2026-05-22] "Make everything dynamic" pass missed hardcoded numbers in Section 5
**What happened:** After making Tab 7 fully dynamic (25+ metrics queried from DB), Section 5 (Recovery Rate) still had `$987,798`, `$4,989,889`, and `19.8%` hardcoded as string literals — leftover from the Postgres era.
**Why it failed:** The dynamic-numbers refactor focused on Sections 1-2 (the heaviest hardcoding) and the data lineage section, but didn't audit every prose string in the file for embedded dollar figures. Manual review missed it; the 3-agent code review caught it.
**What we learned:** After a "make it dynamic" pass, always run the code review before committing. Automated reviewers catch literal-vs-computed inconsistencies that manual scanning misses, especially in long prose strings where numbers blend into text.

## [2026-12-03] The 2026-11-11 rate fix missed two SQL files
**What happened:** The fix said four places map a trade rate. There are six. Two SQL files kept Kroger and Sprouts on the regional rate until today.
**Why it failed:** The list of places was not checked with a search for `trade_spend_pct_regional`, and no test ran the SQL files.
**What we learned:** Search for the fallback column, list every use, and test every use before calling the fix done.

## [2026-12-16] First warehouse waste-window fix assumed every week was present
**What happened:** The fix set the waste window to `n_weeks x 7` days. Code review found that a missing week makes that shorter than the span the revenue covers, so deductions in the oldest week were dropped.
**Why it failed:** The window was built from a count of weeks, not from the dates that bound the revenue (`oldest`, `max_ts`).
**What we learned:** Build a numerator's window from the same boundary values as its denominator's, and test a gapped grid.

## [2026-12-16] A fresh clone cannot build the workbook
**What happened:** A scratch rebuild of the database from the vendored generator (`cinderhaven-data/scripts/build_db.py`) finished, but `generate_workbook` failed on it: `no such column: trade_spend_pct_sprouts`. The pinned figures need the platform snapshot, which is gitignored.
**Why it failed:** The submodule was retired 2026-07-14 and the docs kept saying it supplies the database. Nobody tested a clone without the local database.
**What we learned:** After changing how data reaches a repo, run the Quick start from a clean copy. Logged for the owner; the docs now say so.

## [2026-12-18] The first public snapshot carried real company names
**What happened:** The `snapshot-2026-11-05` release went up with real retailer, carrier and auditor names in the data. It was withdrawn the same day and replaced with a labelled file.
**Why it failed:** The label check reads documents, not database files, so nothing looked inside the download before it was published.
**What we learned:** Scan a data file's contents before publishing it. `tests/test_public_names.py` now does.

## [2026-12-18] The label check passed while real names sat beside rates and counts
**What happened:** `scripts/check_retailer_labels.py` was clean, but 13 files still had real names beside Cinderhaven rates, store counts and SKU counts.
**Why it failed:** The check looks for a name beside a dollar amount only. The other figures were found by searching for each name and reading every hit.
**What we learned:** A clean label check covers dollar figures only. Search by name as well when a document gains a rate or a count. The script is vendored from the platform, so widening it belongs there.
