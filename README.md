# Personal Finance & Expense Tracker

Command-line program for recording income and expenses, organising them by
category, setting monthly budgets and viewing summaries.

- **Module:** Principles of Programming (UFCFHS-30-1), Portfolio
- **Language:** Python 3 (standard library only, no external packages)

## How to run
```
python3 src/main.py
```
Data is saved to `data/transactions.json` (created automatically on first run).

## Project structure
| Path | Purpose |
|---|---|
| `src/` | Source code |
| `docs/design.md` | Problem, requirements, design decisions, evaluation |
| `docs/testing.md` | Test plan, results, defects and fixes |
| `docs/security.md` | Risks, mitigations, residual risks |
| `docs/references.md` | References, acknowledgements, AI use |
| `tests/` | Evidence of testing (screenshots, logs) |

## Status
Phase 1 and 2 complete. Phase 3 (testing): 49-case plan written, manual run in progress. Phase 4 (security): review done, see docs/security.md.

## Automated checks
```
python3 tests/check_storage_validation.py
python3 tests/check_transactions.py
python3 tests/check_edit_delete.py
python3 tests/check_reports.py
python3 tests/check_security.py
python3 tests/run_test_plan.py   # replays the 49 cases in docs/testing.md
```
