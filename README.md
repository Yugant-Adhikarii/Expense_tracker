# Personal Finance & Expense Tracker

A command-line program for recording income and expenses, organising them by
category, setting monthly budgets and seeing monthly summaries.

- **Module:** Principles of Programming (UFCFHS-30-1), Portfolio, 2026/27
- **Language:** Python 3 (standard library only; no packages to install)
- **Requires:** Python 3.10 or newer

## How to run
From the project folder:
```
python3 src/main.py
```
On Windows use `python src\main.py` (or `py src\main.py`) in Command Prompt or PowerShell; use `python` instead of `python3` in every command below. Characters your console cannot display appear as `?`. Your data is saved automatically to
`data/transactions.json`, which is created on first use.

## What it does
| Menu option | Feature |
|---|---|
| 1 | Add an income or expense (date, amount, category, description) |
| 2 | View, search and filter transactions (category, type, date range, keyword) |
| 3 | Edit a transaction |
| 4 | Delete a transaction (asks for confirmation) |
| 5 | Monthly summary: income, expenses, balance, spending per category |
| 6 | Compare a month's spending with budgets (warning at 80%, alert when over) |
| 7 | Set, change or remove a monthly budget for a category |
| 8 | Exit |

At any prompt, type `c` to cancel the current entry. Amounts are typed like
`12` or `12.50`; dates as `YYYY-MM-DD`; months as `YYYY-MM`.

## Project structure
| Path | Purpose |
|---|---|
| `src/main.py` | Menu and program flow |
| `src/validation.py` | All input checking |
| `src/transactions.py` | Add, edit, delete, find, filter |
| `src/reports.py` | Summaries, budget checks, text tables |
| `src/storage.py` | Safe loading and saving of the data file |
| `docs/design.md` | Problem, requirements, design decisions, pseudocode, evaluation |
| `docs/testing.md` | Test plan (49 cases), results, defects and fixes |
| `docs/security.md` | Risks, mitigations, residual risks, security checks |
| `docs/references.md` | References, acknowledgements, use of AI |
| `tests/` | Automated checks, test cases, sample data, screenshot evidence |

## Testing
Manual test cases and results are in `docs/testing.md`. Automated checks (each prints `FAILURES: 0` when all pass):
```
python3 tests/check_storage_validation.py
python3 tests/check_transactions.py
python3 tests/check_edit_delete.py
python3 tests/check_reports.py
python3 tests/check_security.py
python3 tests/run_test_plan.py      # replays the 49 cases in docs/testing.md
```

## Design and security in brief
- Money is stored as whole cents (integers) to avoid rounding errors.
- Every input is validated before it is used; the data file is validated when loaded.
- Saving writes a temporary file and swaps it in, so a crash cannot corrupt existing data. The file is created with owner-only permissions.
- See `docs/design.md` and `docs/security.md` for the reasoning, and for known limitations.

## Status
Complete. Features frozen; documentation and evidence in `docs/` and `tests/`.
