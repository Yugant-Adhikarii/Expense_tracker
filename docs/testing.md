# Testing Documentation

## 1. Approach
Testing is manual: every case below is run through the real menu of the program and the on-screen result is compared with the expected result. Cases are written from the requirements in `docs/design.md` (IDs M1-M7, S1-S3) and cover three kinds of input:

- **Normal**: typical use.
- **Boundary**: values at the edge of what is allowed (smallest and largest amounts, exactly 80% of a budget, month ends, leap day).
- **Invalid**: input the program must refuse without crashing.

Small automated scripts in `tests/` also check the logic functions directly (section 5). They supplement the manual cases and do not replace them.

## 2. Test environment
| Item | Value |
|---|---|
| Python version (`python3 --version`) | |
| Operating system | |
| Date(s) tested | |
| Tester | |

## 3. How to prepare each case
Run each case from the project folder with `python3 src/main.py`. **Type the inputs in the order shown, pressing Enter after each one.** `Enter` means press Enter without typing anything. After the listed inputs, choose `8` to exit.

| Start state | Preparation before the run |
|---|---|
| **A** | Copy `tests/dataset_a.json` to `data/transactions.json` (replace the file). It holds the 6 transactions below. |
| **Empty** | Delete `data/transactions.json` if it exists. |
| **Bad JSON** | Replace `data/transactions.json` with a file containing only: `{this is not json` |
| **Bad content** | Copy `tests/dataset_a.json` to `data/transactions.json`, then change `"amount_cents": 2550` to `"amount_cents": -2550`. |

**Dataset A**
| ID | Date | Type | Amount | Category | Description |
|---|---|---|---|---|---|
| 1 | 2026-12-01 | income | 1,500.00 | Salary | December pay |
| 2 | 2026-12-03 | expense | 25.50 | Food | Lunch |
| 3 | 2026-12-10 | expense | 14.50 | Food | Dinner |
| 4 | 2026-12-11 | expense | 10.00 | Transport | Bus |
| 5 | 2026-11-30 | expense | 99.00 | Food | Old |
| 6 | 2026-12-12 | expense | 50.00 | Fun | Cinema |

Re-prepare the start state before every case, so one case cannot affect the next.

## 4. Test cases
Fill in **Actual**, **Pass/Fail** and **Evidence** while running each case. Evidence is a screenshot named after the case ID (for example `TC12.png`) saved in `tests/evidence/`.

| ID | Req | Type | Start | What is tested | Inputs | Expected result | Actual result | Pass/Fail | Evidence |
|---|---|---|---|---|---|---|---|---|---|
| TC01 | M1 | Normal | Empty | Add an income transaction | `1` → `2026-12-01` → `1` → `1500` → `salary` → `December pay` | Confirmation: `Saved: #1 income 1,500.00 in Salary on 2026-12-01.` | | | |
| TC02 | M1 | Normal | A | Add an expense; press Enter for date and description | `1` → Enter → `2` → `12.50` → `food` → Enter | Saved as #7, dated today, `expense 12.50 in Food` | | | |
| TC03 | M1 | Normal | A | Category is tidied up | `1` → `2026-12-15` → `2` → `5` → `eating OUT` → Enter | Category stored as `Eating Out` | | | |
| TC04 | M1 | Boundary | A | Smallest valid amount | `1` → `2026-12-15` → `2` → `0.01` → `test` → Enter | Accepted: `expense 0.01 in Test` | | | |
| TC05 | M1 | Boundary | A | Largest valid amount | `1` → `2026-12-15` → `2` → `1000000000.00` → `test` → Enter | Accepted: `1,000,000,000.00` | | | |
| TC06 | M6 | Boundary | A | Amount just above the limit | `1` → `2026-12-15` → `2` → `1000000000.01` → `c` | `Amount is too large.` then `Cancelled.` | | | |
| TC07 | M1 | Boundary | A | Leap day in a leap year | `1` → `2028-02-29` → `2` → `1` → `test` → Enter | Accepted: `on 2028-02-29` | | | |
| TC08 | M6 | Invalid | A | Invalid amounts: letters, negative, 3 decimals, comma | `1` → `2026-12-15` → `2` → `abc` → `-5` → `12.345` → `12,50` → `c` | Each is rejected with `Use a positive number like 12 or 12.50.`; no crash | | | |
| TC09 | M6 | Invalid | A | Amount zero | `1` → `2026-12-15` → `2` → `0` → `c` | `Amount must be above 0.` | | | |
| TC10 | M6 | Invalid | A | Invalid dates: 30 Feb, wrong format, 29 Feb in a non-leap year | `1` → `2026-02-30` → `04-12-2026` → `2027-02-29` → `c` | `That date does not exist.` (twice) and `Use the format YYYY-MM-DD, for example 2026-12-31.` | | | |
| TC11 | M6 | Invalid | A | Invalid transaction type | `1` → `2026-12-15` → `3` → `c` | `Please choose one of: 1, 2.` | | | |
| TC12 | M6 | Invalid | A | Empty category (spaces only) | `1` → `2026-12-15` → `2` → `5` → `   ` → `c` | `Category is required.` | | | |
| TC13 | M6 | Boundary | A | Category of 61 characters (limit is 60) | `1` → `2026-12-15` → `2` → `5` → 61 letters x → `c` | `Category must be 60 characters or fewer.` | | | |
| TC14 | M6 | Invalid | A | Invalid menu choices: 9, abc, empty | `9` → `abc` → Enter | `Invalid choice.` each time; no crash | | | |
| TC15 | M6 | Normal | A | Cancel part-way through an add, then view all | `1` → `2026-12-15` → `2` → `5` → `c` → `2` → Enter → Enter → Enter → Enter → Enter | `Cancelled.`; table still shows 6 transactions | | | |
| TC16 | M6 | Invalid | A | Input ends suddenly (Ctrl+D) at the menu | Start the program, then press Ctrl+D (Windows: Ctrl+Z then Enter) | Program says goodbye and exits; no error message or traceback | | | |
| TC17 | M2 | Normal | A | View all transactions | `2` → Enter → Enter → Enter → Enter → Enter | Table of 6 rows, sorted by date; last line `6 shown | income 1,500.00 | expenses 199.00 | balance 1,301.00` | | | |
| TC18 | M2 | Boundary | Empty | View with no transactions | `2` → Enter → Enter → Enter → Enter → Enter | `No transactions found.` | | | |
| TC19 | S3 | Normal | A | Filter by category, typed in lowercase | `2` → `food` → Enter → Enter → Enter → Enter | 3 shown (IDs 2, 3, 5): `expenses 139.00` | | | |
| TC20 | S3 | Normal | A | Filter by type: expense | `2` → Enter → `2` → Enter → Enter → Enter | 5 shown: `expenses 199.00` | | | |
| TC21 | S3 | Boundary | A | Date range 2026-12-01 to 2026-12-10 (both ends included) | `2` → Enter → Enter → `2026-12-01` → `2026-12-10` → Enter | 3 shown (IDs 1, 2, 3): `income 1,500.00 | expenses 40.00 | balance 1,460.00` | | | |
| TC22 | S3 | Invalid | A | 'From' date after 'to' date | `2` → Enter → Enter → `2026-12-31` → `2026-12-01` | `The 'from' date is after the 'to' date, so nothing can match.` | | | |
| TC23 | S3 | Normal | A | Keyword search: bus | `2` → Enter → Enter → Enter → Enter → `bus` | 1 shown (ID 4, Transport, Bus) | | | |
| TC24 | S3 | Boundary | A | Filter with no matches | `2` → `rent` → Enter → Enter → Enter → Enter | `No transactions found.` | | | |
| TC25 | M3 | Normal | A | Edit only the amount of #2 to 30; confirm | `3` → `2` → Enter → Enter → `30` → Enter → Enter → `y` | `Updated:` row shows 30.00; date, category and description unchanged (Food, Lunch) | | | |
| TC26 | M3 | Boundary | A | Edit #2 but press Enter on every field | `3` → `2` → Enter → Enter → Enter → Enter → Enter | `Nothing was changed.` | | | |
| TC27 | M3 | Normal | A | Edit #2 amount to 30 but answer n at confirmation | `3` → `2` → Enter → Enter → `30` → Enter → Enter → `n` | `Cancelled. Nothing was changed.`; no `Updated:` | | | |
| TC28 | M3 | Invalid | A | Edit an ID that does not exist | `3` → `99` | `No transaction with ID 99.` | | | |
| TC29 | M3 | Invalid | A | Edit with invalid IDs: letters, zero | `3` → `abc` → `0` → `c` | `Enter the ID number shown in the table, for example 3.` (twice), then `Cancelled.` | | | |
| TC30 | M3 | Invalid | A | Invalid new amount, then a valid one | `3` → `2` → Enter → Enter → `abc` → `30` → Enter → Enter → `y` | Error `Use a positive number...`, then `Updated:` | | | |
| TC31 | M3 | Boundary | A | Clear the description of #2 with `-` | `3` → `2` → Enter → Enter → Enter → Enter → `-` → `y` | `Updated:`; description of #2 is empty in the data file | | | |
| TC32 | M4 | Normal | A | Delete #4 and confirm; then view all | `4` → `4` → `y` → `2` → Enter → Enter → Enter → Enter → Enter | `Deleted transaction #4.`; table now shows 5 transactions | | | |
| TC33 | M4 | Normal | A | Delete #4 but answer n | `4` → `4` → `n` | `Cancelled. Nothing was deleted.` | | | |
| TC34 | M4 | Invalid | A | Delete an ID that does not exist | `4` → `99` | `No transaction with ID 99.` | | | |
| TC35 | M4 | Boundary | A | Delete the newest (#6), then add: new ID must not reuse 6 | `4` → `6` → `y` → `1` → `2026-12-20` → `2` → `5` → `x` → Enter | `Deleted transaction #6.` then `Saved: #7` | | | |
| TC36 | M5 | Normal | A | Add a transaction, exit, restart the program, view all | Run 1: `1` → `2026-12-15` → `2` → `5` → `test` → Enter **Restart program** Run 2: `2` → Enter → Enter → Enter → Enter → Enter | After restart the table shows 7 transactions including `Test` | | | |
| TC37 | M5 | Boundary | Empty | Start with no data file |  | `No data file found. Starting with an empty record.` | | | |
| TC38 | M5 | Invalid | Bad JSON | Start with a data file that is not valid JSON |  | Warning that the file could not be read; file kept as `transactions.json.corrupt`; program runs | | | |
| TC39 | M5 | Invalid | Bad content | Start with valid JSON but a negative amount inside |  | Same warning; bad file kept as `.corrupt`; program runs | | | |
| TC40 | M7 | Normal | A | Monthly summary for 2026-12 (also covers S1 category spending) | `5` → `2026-12` | Income 1,500.00; Expenses 100.00; Balance 1,400.00; categories Fun 50.0%, Food 40.0%, Transport 10.0% | | | |
| TC41 | M7 | Boundary | A | Month with no transactions | `5` → `2026-10` | `No transactions recorded for 2026-10.` | | | |
| TC42 | M7 | Boundary | A | Month boundary: summary for 2026-11 must not include December | `5` → `2026-11` | Expenses 99.00; Balance -99.00; no income | | | |
| TC43 | M7 | Invalid | A | Invalid month 2026-13 | `5` → `2026-13` → `c` | `That month does not exist.` | | | |
| TC44 | S2 | Normal | A | Set a budget for Food of 50 | `7` → `food` → `50` | `Budget for Food is now 50.00 per month.` | | | |
| TC45 | S2 | Boundary | A | Food spent 40.00 of 50.00 in Dec = exactly 80% | `7` → `food` → `50` → `6` → `2026-12` | Food shows `80%` and `warning (80%+ used)` | | | |
| TC46 | S2 | Normal | A | Food budget 100: spent 40.00 = 40% | `7` → `food` → `100` → `6` → `2026-12` | Food shows `40%` and status `ok`; no warning line | | | |
| TC47 | S2 | Boundary | A | Nov: Food spent 99.00 of 50.00 budget | `7` → `food` → `50` → `6` → `2026-11` | `OVER by 49.00` and `OVER BUDGET: Food is over by 49.00.` | | | |
| TC48 | S2 | Normal | A | Remove the Food budget with `r`, then check | `7` → `food` → `50` → `7` → `food` → `r` → `6` → `2026-12` | `Removed the budget for Food.`; Food now `no budget set` | | | |
| TC49 | S2 | Invalid | A | Budget of 0 is rejected | `7` → `food` → `0` → `c` | `Amount must be above 0.` | | | |

## 5. Automated checks (supplementary)
Run from the project folder. Each prints `FAILURES: 0` when everything passes.

| Script | What it checks | Checks passing |
|---|---|---|
| `python3 tests/check_storage_validation.py` | Amount, date, text validation; saving and loading; corrupt files | 47 (failing: 0) |
| `python3 tests/check_transactions.py` | Adding, finding, filtering; money formatting; table output | 23 (failing: 0) |
| `python3 tests/check_edit_delete.py` | Editing, deleting, ID handling; ID and yes/no validators | 30 (failing: 0) |
| `python3 tests/run_test_plan.py` | Replays all 49 cases of section 4 automatically in a temporary copy (regression aid after fixes; does not replace the manual run) | 49 (failing: 0) |
| `python3 tests/check_reports.py` | Monthly totals, budget thresholds (79.99%, 80%, 100%, 100.01%), month validation | 41 (failing: 0) |

## 6. Requirement coverage
| Requirement | Test cases |
|---|---|
| M1 | TC01, TC02, TC03, TC04, TC05, TC07 |
| M2 | TC17, TC18 |
| M3 | TC25, TC26, TC27, TC28, TC29, TC30, TC31 |
| M4 | TC32, TC33, TC34, TC35 |
| M5 | TC36, TC37, TC38, TC39 |
| M6 | TC06, TC08, TC09, TC10, TC11, TC12, TC13, TC14, TC15, TC16 |
| M7 | TC40, TC41, TC42, TC43 |
| S1 | TC40 |
| S2 | TC44, TC45, TC46, TC47, TC48, TC49 |
| S3 | TC19, TC20, TC21, TC22, TC23, TC24 |

C1 and C2 (the Could requirements) were not built and are out of scope. S1 (spending per category) is shown by the monthly summary.

## 7. Defects and fixes
| # | Found by | Description | Cause | Fix | Retested |
|---|---|---|---|---|---|
| 1 | Automated check | `parse_amount` accepted Arabic-Indic digits (`١٢` became 12.00) | Regex `\d` matches Unicode digits, not only 0-9 | Replaced `\d` with `[0-9]` in the amount and date patterns (`validation.py`) | Yes, `tests/check_storage_validation.py` passes |

*(Add every defect found while running section 4 here: what broke, why, what you changed, and the case that now passes.)*

## 8. Evaluation of testing
*(Complete after running the cases: how many passed first time, what the defects taught you, which areas are least well tested, such as very large data files and Windows-specific file behaviour, and what you would add next.)*
