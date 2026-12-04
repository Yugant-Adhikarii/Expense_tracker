"""Personal Finance & Expense Tracker: menu and program flow.

Run with:  python3 src/main.py
Design reference: docs/design.md section 3.1.
"""

import copy
import os
import sys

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


def pick_transaction(data, action):
    """Ask for an ID and return that transaction, or None (cancelled / not found)."""
    print(f"\n{action} transaction (type 'c' to cancel; use option 2 to look up the ID)")
    transaction_id = validation.ask("Transaction ID: ", validation.parse_id)
    if transaction_id is None:
        print("Cancelled.")
        return None
    transaction = transactions.find_by_id(data, transaction_id)
    if transaction is None:
        print(f"No transaction with ID {transaction_id}.")
        return None
    print(reports.format_table([transaction]))
    return transaction


def edit_flow(data):
    """Menu option 3: change fields of one transaction. Enter keeps the current value."""
    transaction = pick_transaction(data, "Edit")
    if transaction is None:
        return
    print("Press Enter to keep the current value.")

    date = validation.ask(f"Date [{transaction['date']}]: ", optional(validation.parse_date))
    if date is None:
        return print("Cancelled.")
    type_key = validation.ask(f"Type [{transaction['type']}] (1 = income, 2 = expense): ",
                              optional(validation.parse_choice, ["1", "2"]))
    if type_key is None:
        return print("Cancelled.")
    amount = validation.ask(f"Amount [{reports.format_money(transaction['amount_cents'])}]: ",
                            optional(validation.parse_amount))
    if amount is None:
        return print("Cancelled.")
    category = validation.ask(f"Category [{transaction['category']}]: ",
                              optional(validation.parse_text, "Category"))
    if category is None:
        return print("Cancelled.")
    description = validation.ask(f"Description [{transaction['description']}] ('-' clears it): ",
                                 optional(validation.parse_text, "Description"))
    if description is None:
        return print("Cancelled.")
    if description == "-":
        description = ""            # explicit request to empty the description
    elif description == "":
        description = None          # blank = keep

    changes = {"date": date or None, "type_": TYPE_NAMES.get(type_key),
               "amount_cents": amount or None, "category": category or None,
               "description": description}
    if all(value is None for value in changes.values()):
        return print("Nothing was changed.")

    confirm = validation.ask("Save these changes? (y/n): ", validation.parse_yes_no)
    if not confirm:                 # False (n) or None (cancelled)
        return print("Cancelled. Nothing was changed.")

    snapshot = copy.deepcopy(data)
    updated = transactions.edit_transaction(data, transaction["id"], **changes)
    if save_or_rollback(data, snapshot):
        print("Updated:")
        print(reports.format_table([updated]))


def delete_flow(data):
    """Menu option 4: delete one transaction after confirmation."""
    transaction = pick_transaction(data, "Delete")
    if transaction is None:
        return
    confirm = validation.ask("Delete this transaction permanently? (y/n): ", validation.parse_yes_no)
    if not confirm:
        return print("Cancelled. Nothing was deleted.")

    snapshot = copy.deepcopy(data)
    transactions.delete_transaction(data, transaction["id"])
    if save_or_rollback(data, snapshot):
        print(f"Deleted transaction #{transaction['id']}.")


def ask_month():
    """Ask which month to report on. Returns 'YYYY-MM' or None if cancelled."""
    month = validation.ask("Month YYYY-MM (Enter = this month): ", validation.parse_month_or_current)
    if month is None:
        print("Cancelled.")
    return month


def summary_flow(data):
    """Menu option 5: income, expenses and balance for one month."""
    print("\nMonthly summary (type 'c' to cancel)")
    month = ask_month()
    if month:
        print()
        print(reports.format_summary(reports.monthly_summary(data["transactions"], month)))


def budget_check_flow(data):
    """Menu option 6: spending per category compared with budgets."""
    print("\nCategory spending and budget check (type 'c' to cancel)")
    month = ask_month()
    if month:
        summary = reports.monthly_summary(data["transactions"], month)
        rows = reports.check_budgets(summary["by_category"], data["budgets"])
        print()
        print(reports.format_budget_report(rows, month))


def set_budget_flow(data):
    """Menu option 7: set, change or remove the monthly budget for a category."""
    print("\nSet category budget (type 'c' to cancel)")
    if data["budgets"]:
        print("Current monthly budgets:")
        for name, cents in sorted(data["budgets"].items()):
            print(f"  {name:<20} {reports.format_money(cents):>12}")
    category = validation.ask("Category: ", validation.parse_text, "Category")
    if category is None:
        return print("Cancelled.")
    category = transactions.normalise_category(category)
    amount = validation.ask("Monthly budget (e.g. 300 or 300.50, 'r' to remove): ",
                            validation.parse_budget_amount)
    if amount is None:
        return print("Cancelled.")

    snapshot = copy.deepcopy(data)
    if amount == "remove":
        if category not in data["budgets"]:
            return print(f"{category} has no budget to remove.")
        del data["budgets"][category]
        message = f"Removed the budget for {category}."
    else:
        data["budgets"][category] = amount
        message = f"Budget for {category} is now {reports.format_money(amount)} per month."
    if save_or_rollback(data, snapshot):
        print(message)


def make_console_safe():
    """Stop odd characters from crashing the program.

    Some consoles (for example older Windows code pages, or redirected output)
    cannot display every character. By default Python then raises an error;
    here unsupported characters are shown as '?' instead. Works on any OS.
    """
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError, OSError):
            pass            # stream cannot be reconfigured (for example, replaced by a test)


def main():
    make_console_safe()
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
        elif choice == "3":
            edit_flow(data)
        elif choice == "4":
            delete_flow(data)
        elif choice == "5":
            summary_flow(data)
        elif choice == "6":
            budget_check_flow(data)
        elif choice == "7":
            set_budget_flow(data)
        elif choice == "8":
            break

    print("Goodbye. All changes were saved as you made them.")


if __name__ == "__main__":
    main()
