"""Personal Finance & Expense Tracker: menu and program flow.

Run with:  python3 src/main.py
Design reference: docs/design.md section 3.1.
"""

import copy
import os

import reports
import transactions
import validation
from storage import STATUS_CORRUPT, STATUS_MISSING, load_data, save_data

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "transactions.json")

MENU = """
=== Personal Finance Tracker ===
1. Add transaction
2. View / search / filter transactions
3. Edit transaction
4. Delete transaction
5. Monthly summary
6. Category spending and budget check
7. Set category budget
8. Exit
"""

TYPE_NAMES = {"1": "income", "2": "expense"}


def save_or_rollback(data, snapshot):
    """Save data. If saving fails, restore the snapshot so memory matches the file."""
    if save_data(DATA_PATH, data):
        return True
    data.clear()
    data.update(snapshot)
    print("Could not save the data file. The change was NOT applied.")
    return False


def optional(parser, *args):
    """Wrap a parser so a blank answer means 'skip this filter' (returns '')."""
    def wrapper(text):
        if text.strip() == "":
            return "", None
        return parser(text, *args)
    return wrapper


def add_flow(data):
    """Menu option 1: ask for each field, validate, save."""
    print("\nAdd transaction (type 'c' at any prompt to cancel)")
    date = validation.ask("Date YYYY-MM-DD (Enter = today): ", validation.parse_date_or_today)
    if date is None:
        return print("Cancelled.")
    type_key = validation.ask("Type (1 = income, 2 = expense): ", validation.parse_choice, ["1", "2"])
    if type_key is None:
        return print("Cancelled.")
    amount = validation.ask("Amount (e.g. 12.50): ", validation.parse_amount)
    if amount is None:
        return print("Cancelled.")
    category = validation.ask("Category (e.g. Food): ", validation.parse_text, "Category")
    if category is None:
        return print("Cancelled.")
    description = validation.ask("Description (optional): ", validation.parse_text, "Description", True)
    if description is None:
        return print("Cancelled.")

    snapshot = copy.deepcopy(data)
    t = transactions.add_transaction(data, date, TYPE_NAMES[type_key], amount, category, description)
    if save_or_rollback(data, snapshot):
        print(f"Saved: #{t['id']} {t['type']} {reports.format_money(t['amount_cents'])} "
              f"in {t['category']} on {t['date']}.")


def view_flow(data):
    """Menu option 2: optional filters, then a table. Blank answer = no filter."""
    print("\nView transactions. Press Enter to skip any filter ('c' cancels).")
    category = validation.ask("Category: ", optional(validation.parse_text, "Category"))
    if category is None:
        return print("Cancelled.")
    type_key = validation.ask("Type (1 = income, 2 = expense, Enter = both): ",
                              optional(validation.parse_choice, ["1", "2"]))
    if type_key is None:
        return print("Cancelled.")
    date_from = validation.ask("From date YYYY-MM-DD: ", optional(validation.parse_date))
    if date_from is None:
        return print("Cancelled.")
    date_to = validation.ask("To date YYYY-MM-DD: ", optional(validation.parse_date))
    if date_to is None:
        return print("Cancelled.")
    if date_from and date_to and date_from > date_to:
        return print("The 'from' date is after the 'to' date, so nothing can match.")
    keyword = validation.ask("Keyword in description/category: ", optional(validation.parse_text, "Keyword"))
    if keyword is None:
        return print("Cancelled.")

    found = transactions.filter_transactions(
        data["transactions"], category, TYPE_NAMES.get(type_key), date_from, date_to, keyword)
    print()
    print(reports.format_table(found))


def main():
    data, status = load_data(DATA_PATH)
    if status == STATUS_MISSING:
        print("No data file found. Starting with an empty record.")
    elif status == STATUS_CORRUPT:
        print("The data file could not be read. It was kept as transactions.json.corrupt "
              "and the program is starting with an empty record.")

    while True:
        print(MENU)
        raw = validation.read_line("Choose 1-8: ")
        if raw is None:
            break                                  # input ended: leave cleanly
        choice, error = validation.parse_choice(raw, [str(n) for n in range(1, 9)])
        if error:
            print("Invalid choice.", error)
        elif choice == "1":
            add_flow(data)
        elif choice == "2":
            view_flow(data)
        elif choice == "8":
            break
        else:
            print("This option is not built yet.")   # steps 11-13 of the roadmap

    print("Goodbye. All changes were saved as you made them.")


if __name__ == "__main__":
    main()
