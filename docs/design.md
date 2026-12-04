# Design Documentation

**Language:** Python 3 (standard library only).

## 1. Problem
People often lose track of where their money goes because spending is
recorded informally or not at all. This program lets one user record income
and expenses, group them by category, set monthly budgets and see a summary
of their finances, using a simple text menu.

## 2. Requirements
IDs are used in the test plan so every requirement can be traced to tests.

### Must
| ID | Requirement |
|---|---|
| M1 | Add a transaction: date, type (income/expense), amount, category, description |
| M2 | View all transactions |
| M3 | Edit a transaction |
| M4 | Delete a transaction |
| M5 | Save data to a file and load it on start-up |
| M6 | Validate all input (amount, date, menu choice, empty text); never crash on bad input |
| M7 | Monthly summary: total income, total expenses, balance |

### Should
| ID | Requirement |
|---|---|
| S1 | Spending per category for a chosen month |
| S2 | Set a monthly budget per category and warn when it is exceeded |
| S3 | Search/filter by category, type or date range |

### Could
| ID | Requirement |
|---|---|
| C1 | Export a report to CSV |
| C2 | Sort transactions by date or amount |

### Out of scope
Multiple users, passwords, graphical interface, bank integration.

## 3. Proposed solution (draft, to be confirmed in step 5-6)
- Menu-driven command-line program.
- A transaction is a dictionary: `id, date, type, amount_cents, category, description`.
- Money stored as **integer cents** to avoid floating-point errors (e.g. 0.1 + 0.2).
- All transactions are held in a list and saved as JSON.

### Planned modules
| Module | Responsibility |
|---|---|
| `main.py` | Menu loop and program flow |
| `transactions.py` | Add, edit, delete, search |
| `storage.py` | Load and save the JSON file safely |
| `reports.py` | Summaries and budget checks |
| `validation.py` | All input checking in one place |

## 4. Design decisions and alternatives
*(to complete in steps 5-7)*

## 5. Evaluation
*(to complete in Phase 5)*
