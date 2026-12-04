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

## 3. Proposed solution
A menu-driven command-line program. The user picks an option, the program
asks for any input, validates it, performs the action and returns to the menu
until the user chooses Exit. Data is loaded on start-up and saved after every
change, so nothing is lost if the program is closed.

### 3.1 Program flow
```mermaid
flowchart TD
    A([Start]) --> B[Load data file]
    B --> C{File OK?}
    C -- missing --> D[Start with empty list]
    C -- corrupt --> E[Warn user, back up bad file, start empty]
    C -- yes --> F
    D --> F
    E --> F
    F[Show main menu] --> G[/Read choice/]
    G --> H{Valid choice 1-8?}
    H -- no --> I[Show error] --> F
    H -- yes --> J{Choice}
    J -- 1 --> K[Add transaction]
    J -- 2 --> L[View / search / filter]
    J -- 3 --> M[Edit transaction]
    J -- 4 --> N[Delete transaction]
    J -- 5 --> O[Monthly summary]
    J -- 6 --> P[Category spending + budget check]
    J -- 7 --> Q[Set category budget]
    J -- 8 --> R([Save and exit])
    K --> S[Save data file]
    M --> S
    N --> S
    Q --> S
    S --> F
    L --> F
    O --> F
    P --> F
```

### 3.2 Modules and functions
| Module | Functions | Responsibility |
|---|---|---|
| `main.py` | `main()`, `show_menu()` | Menu loop, calls the other modules |
| `validation.py` | `parse_amount(text)`, `parse_date(text)`, `get_choice(prompt, options)`, `get_text(prompt)` | All input checking. Returns a clean value or `None` |
| `storage.py` | `load_data(path)`, `save_data(path, data)` | Read and write the JSON file safely |
| `transactions.py` | `add_transaction()`, `edit_transaction()`, `delete_transaction()`, `find_by_id()`, `filter_transactions()` | Work on the list of transactions |
| `reports.py` | `monthly_summary(txs, year, month)`, `spending_by_category()`, `check_budgets()`, `format_money(cents)` | Calculations and display |

Rule: only `main.py` and `validation.py` use `input()`; only `storage.py`
touches the file. This keeps each module testable on its own.

## 4. Design decisions and alternatives
| Decision | Chosen | Alternatives considered | Why |
|---|---|---|---|
| Interface | Command-line menu | Tkinter GUI, web app | A GUI is optional in the brief; effort is better spent on reliability, testing and security |
| Money type | Integer cents | `float`, `decimal.Decimal` | `float` gives errors (0.1 + 0.2 = 0.30000000000000004). `Decimal` is correct but needs conversion to JSON. Integers are exact, simple and JSON-friendly |
| In-memory structure | List of dictionaries | Dictionary keyed by id, list of classes | Keeps insertion order and maps directly to JSON. Finding by id is a linear search, which is fine for personal-scale data (hundreds or thousands of records). Limitation noted for evaluation |
| Storage | JSON file | CSV, SQLite | JSON keeps types and nested budgets, is human-readable and needs no libraries. CSV is flat and awkward for budgets. SQLite is more robust but overkill and adds SQL-injection concerns outside the module scope |
| Saving | Write to a temporary file, then replace the original (`os.replace`) | Overwrite the file directly | A crash during a direct write could leave a half-written, corrupt file. Replacing is atomic |
| Validation | One module, used before any data is stored | Checks scattered through the code | One place to test and fix; no unchecked data reaches the file |
| Ids | Increasing integer stored in the file (`next_id`) | Position in list, random UUID | Positions change after deletion; UUIDs are hard for a user to type |

### 3.3 Data file format (`data/transactions.json`)
```json
{
  "version": 1,
  "next_id": 3,
  "transactions": [
    {"id": 1, "date": "2026-12-01", "type": "income",  "amount_cents": 150000, "category": "Salary", "description": "December pay"},
    {"id": 2, "date": "2026-12-03", "type": "expense", "amount_cents": 2550,   "category": "Food",   "description": "Lunch"}
  ],
  "budgets": {"Food": 30000, "Transport": 10000}
}
```

## 5. Pseudocode for the three hardest functions

### 5.1 `parse_amount(text)` — text to cents (covers M6)
```
FUNCTION parse_amount(text):
    text = trim spaces from text
    IF text is empty:                      RETURN None, "Amount required"
    IF text does not match  digits [. 1-2 digits]:   # no signs, no letters, max 2 decimals
                                           RETURN None, "Use a number like 12 or 12.50"
    split text at "." into whole, fraction
    fraction = fraction padded on the right with 0 to 2 digits   # "5" -> "50"
    cents = integer(whole) * 100 + integer(fraction)
    IF cents == 0:                         RETURN None, "Amount must be above 0"
    IF cents > MAX_AMOUNT_CENTS:           RETURN None, "Amount too large"
    RETURN cents, no error
```

### 5.2 `save_data(path, data)` — safe save (covers M5, security)
```
FUNCTION save_data(path, data):
    temp_path = path + ".tmp"
    TRY:
        open temp_path for writing
        write data as JSON
        flush and close
        replace path with temp_path        # atomic: old file is intact until this succeeds
        RETURN True
    ON file error:
        delete temp_path if it exists
        show "Could not save, your data in memory is unchanged"
        RETURN False
```

### 5.3 `monthly_summary` and `check_budgets` (covers M7, S1, S2)
```
FUNCTION monthly_summary(transactions, month):      # month is text 'YYYY-MM' (see note below)
    income = 0; expense = 0; by_category = empty map
    FOR each t IN transactions:
        IF first 7 characters of t.date == month:
            IF t.type == "income":  income += t.amount_cents
            ELSE:                   expense += t.amount_cents
                                    by_category[t.category] += t.amount_cents
    RETURN income, expense, income - expense, by_category

FUNCTION check_budgets(by_category, budgets):
    FOR each category, limit IN budgets:
        spent = by_category[category] (0 if absent)
        IF spent > limit:        print "OVER budget by " + format_money(spent - limit)
        ELSE IF spent >= 0.8 * limit:  print "Warning: 80% of budget used"
```

**Implementation note (differences from this pseudocode).** `monthly_summary` takes the month
as one `YYYY-MM` text value instead of separate year and month numbers: dates are already stored as
`YYYY-MM-DD`, so comparing the first 7 characters is simpler and cannot mismatch. `check_budgets` uses
whole-number maths (`spent * 100 >= limit * 80`) instead of `0.8 * limit`, so the 80% boundary is exact
and no floating-point rounding can affect it.

## 6. Review against requirements
| Requirement | Covered by |
|---|---|
| M1 Add | `add_transaction`, `validation.py` |
| M2 View | `filter_transactions` (no filter = all) |
| M3 Edit / M4 Delete | `edit_transaction`, `delete_transaction`, `find_by_id` |
| M5 Save/load | `storage.py`, 5.2 |
| M6 Validation | `validation.py`, 5.1 |
| M7 Summary | `monthly_summary`, 5.3 |
| S1 Category spending | `monthly_summary` (by_category) |
| S2 Budgets | `check_budgets`, `budgets` in file |
| S3 Search/filter | `filter_transactions` |

All Must requirements are covered, so the Phase 1 gate is passed. C1 (CSV export) and C2 (sorting) were not built: they are Could items, and features were frozen on 3 Jan so that testing and security work could be finished properly. Results are always sorted by date, which covers the most useful part of C2.

## 7. Evaluation
*(Draft written during development. Read it, check every claim against your own testing, and rewrite it in your own words before submitting.)*

### 7.1 Against the requirements
| Requirement | Met? | Evidence |
|---|---|---|
| M1-M7 (add, view, edit, delete, save/load, validation, monthly summary) | Yes | Test cases TC01-TC43 in `docs/testing.md` |
| S1-S3 (category spending, budgets with warnings, search/filter) | Yes | TC19-TC24, TC40, TC44-TC49 |
| C1-C2 (CSV export, sorting) | Not built | Out of the time budget; see section 6 |

### 7.2 What worked well
- **Splitting the program into five modules** made each part small enough to test on its own. Most logic can be checked without typing into the menu, which is why the automated checks were quick to write.
- **Integer cents for money** removed a whole class of rounding bugs. The budget thresholds (exactly 80% and 100%) can be tested exactly.
- **Putting all input checks in one module** meant that defects found there (for example, Unicode digits being accepted) were fixed in one place and covered every input path.
- **Writing hostile test cases before the security fixes** found four real weaknesses in the first version of the storage code (see `docs/security.md` section 3).

### 7.3 Measured limits
I measured the program with 50,000 generated transactions (a data file of 8.7 MB):

| Operation | Time |
|---|---|
| Save the file | about 350 ms |
| Load the file | about 350 ms |
| Filter by category, date range and keyword | about 8 ms |
| Monthly summary | about 7 ms |
| Find one record by ID (worst case, last record) | about 4 ms |

A person adding five transactions a day would need around 27 years to reach 50,000, so the list-of-dictionaries design with a linear search is more than adequate. The 10 MB file-size cap corresponds to roughly 57,000 records. The slowest part is that **every change rewrites the whole file**; at this size that is a third of a second, which would start to be noticeable beyond about 100,000 records.

### 7.4 Limitations
- Command-line interface only. This is a deliberate trade-off: a GUI is optional in the brief and the time went into testing and security instead.
- One currency, no currency symbol, and one budget amount that applies to every month (no per-month budgets).
- No undo. Delete and edit ask for confirmation, but a confirmed change cannot be reversed.
- A typing mistake in a category (for example "Fod") creates a new category; there is no list to pick from.
- A budget that is exactly 100% used is shown as "warning", not "at limit"; only spending above the budget is shown as "OVER".
- Future dates are accepted. This is reasonable for planned expenses, but it is not checked.
- Data is not encrypted and there is no login (see `docs/security.md` section 5).

### 7.5 Alternatives I would reconsider
| Choice | Alternative | When the alternative would be better |
|---|---|---|
| JSON file | SQLite database | If the data grew beyond tens of thousands of records, or several programs needed it at once. A database would also remove the "rewrite the whole file" cost |
| List of dictionaries | Dictionary keyed by ID, or classes | A dictionary gives instant lookup by ID. Classes would add structure and let the code rely on field names rather than text keys |
| Command line | Tkinter or web interface | If the users were not comfortable with a terminal |

### 7.6 What I would do next
1. Add dated backups before each save, which would also make deletes recoverable.
2. Add CSV export (C1).
3. Let the user choose a category from a list to prevent typing mistakes.
4. Add a start-up password and encryption of the data file.
