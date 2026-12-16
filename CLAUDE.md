## Design System

Read `../../reference/lailara-design-system/LAILARA_DESIGN_SYSTEM.md` before any visual work — colors, typography, layout, components, charts, voice, interactions. It is the single source of truth.

---
# Trade Spend Data Diagnostic

## Project Overview
Trade spend diagnostic for Cinderhaven (synthetic CPG brand): a 7-tab Excel
workbook (`build_workbook.py`, `workbook/`), a SQL query library (`sql/`),
memo/defensibility/walkthrough docs, and a client-warehouse adapter
(`warehouse_adapter.py`). Python + openpyxl + pandas over a SQLite snapshot at
`cinderhaven-data/data/cinderhaven_product_master.db` (gitignored, not in git).
Checks: `python validate_workbook.py` (59) and `python -m pytest tests -q`.
CI runs `tests/test_demo_golden.py`, `tests/test_warehouse_adapter.py` and the
canonical drift gate.

## Workflow Commands
- `/log` — Append a decision, progress update, or failure entry to the appropriate tracking file
- `/wrap` — End-of-session summary; updates HANDOFF.md, PLAN.md, and FAILURES.md

## Project Structure
- `PLAN.md` — Goals, phases, and task tracking
- `DECISIONS.md` — Architecture and design decision log
- `HANDOFF.md` — Session summaries and current state for continuity
- `FAILURES.md` — Failures and lessons learned

## Conventions
- `cinderhaven-data/` is a vendored copy of an archived repo: do not edit it; log issues.
- `scripts/prod_guard.py` is vendored from fleet-ops; fix it there.
- Figures must match canon (`reference/canonical_values.json`, retired tokens in `reference/supersedes.txt`); run `python scripts/check_canonical_drift.py`.
- localhost:5432 may be production. Never run `scripts/extract_from_postgres.py` without the owner.

Never write secrets, tokens, or passwords into tracked files, READMEs, or commit messages — use environment variables and secret stores only.
