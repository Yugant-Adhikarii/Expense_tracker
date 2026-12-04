"""Validation module: all input checking lives here.

Parsing functions return (value, error_message). Exactly one of the two is
None, so callers can do:  value, error = parse_amount(text)
Design reference: docs/design.md section 5.1.
"""

import re
from datetime import date, datetime

MAX_AMOUNT_CENTS = 1_000_000_000_00   # 1 billion; stops absurd or overflow-style values
MAX_TEXT_LENGTH = 60                  # for category and description
MAX_INPUT_LENGTH = 200                # hard limit on any raw line read from the user

# ASCII digits only ([0-9], not \d, which also matches other scripts' digits).
# Whole number, optionally followed by a dot and 1 or 2 digits. No signs, letters or spaces.
_AMOUNT_PATTERN = re.compile(r"^[0-9]{1,12}(\.[0-9]{1,2})?$")


def parse_amount(text):
    """Convert text such as '12.5' into integer cents (1250)."""
    text = text.strip()
    if text == "":
        return None, "Amount is required."
    if not _AMOUNT_PATTERN.match(text):
        return None, "Use a positive number like 12 or 12.50."

    whole, _, fraction = text.partition(".")
    fraction = fraction.ljust(2, "0")          # "5" -> "50"
    cents = int(whole) * 100 + int(fraction)

    if cents == 0:
        return None, "Amount must be above 0."
    if cents > MAX_AMOUNT_CENTS:
        return None, "Amount is too large."
    return cents, None


def parse_date(text):
    """Accept a real calendar date in YYYY-MM-DD format; return it as text."""
    text = text.strip()
    if text == "":
        return None, "Date is required."
    # Check the shape first: strptime alone accepts forms like 2026-1-5.
    if not re.match(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", text):
        return None, "Use the format YYYY-MM-DD, for example 2026-12-31."
    try:
        datetime.strptime(text, "%Y-%m-%d")    # rejects 2026-02-30 etc.
    except ValueError:
        return None, "That date does not exist."
    return text, None


def parse_date_or_today(text):
    """Like parse_date, but an empty answer means today's date."""
    if text.strip() == "":
        return date.today().isoformat(), None
    return parse_date(text)


def parse_month_or_current(text):
    """Accept YYYY-MM and return it as text; an empty answer means the current month."""
    text = text.strip()
    if text == "":
        return date.today().strftime("%Y-%m"), None
    if not re.match(r"^[0-9]{4}-[0-9]{2}$", text):
        return None, "Use the format YYYY-MM, for example 2026-12."
    try:
        datetime.strptime(text + "-01", "%Y-%m-%d")    # rejects month 13, 00
    except ValueError:
        return None, "That month does not exist."
    return text, None


def parse_budget_amount(text):
    """An amount like parse_amount, or the letter r meaning 'remove this budget'."""
    if text.strip().lower() == "r":
        return "remove", None
    return parse_amount(text)


def parse_text(text, field_name="Text", allow_empty=False):
    """Clean a free-text field (category, description)."""
    # Remove control characters (tabs, escape codes, etc.) and extra spaces.
    cleaned = "".join(ch for ch in text if ch.isprintable()).strip()
    if cleaned == "":
        if allow_empty:
            return "", None
        return None, f"{field_name} is required."
    if len(cleaned) > MAX_TEXT_LENGTH:
        return None, f"{field_name} must be {MAX_TEXT_LENGTH} characters or fewer."
    return cleaned, None


def parse_id(text):
    """A transaction id: a positive whole number (ASCII digits only)."""
    text = text.strip()
    if not re.match(r"^[0-9]{1,9}$", text) or int(text) == 0:
        return None, "Enter the ID number shown in the table, for example 3."
    return int(text), None


def parse_yes_no(text):
    """Return True for y/yes, False for n/no (so ask() needs 'is None' to detect cancel)."""
    answer = text.strip().lower()
    if answer in ("y", "yes"):
        return True, None
    if answer in ("n", "no"):
        return False, None
    return None, "Please answer y or n."


def parse_choice(text, valid_options):
    """Check that text is one of valid_options (a list of strings)."""
    text = text.strip()
    if text in valid_options:
        return text, None
    return None, "Please choose one of: " + ", ".join(valid_options) + "."


def read_line(prompt):
    """Read one line from the user, trimmed to a safe length.

    Returns None if input has ended (Ctrl+D) or the user pressed Ctrl+C, so
    the caller can exit cleanly instead of crashing with a traceback.
    """
    try:
        return input(prompt)[:MAX_INPUT_LENGTH]
    except (EOFError, KeyboardInterrupt):
        print()
        return None


def ask(prompt, parser, *args):
    """Keep asking until the parser accepts the input. Returns None if input ends.

    Typing 'c' cancels the current entry and also returns None.
    """
    while True:
        raw = read_line(prompt)
        if raw is None or raw.strip().lower() == "c":
            return None
        value, error = parser(raw, *args)
        if error is None:
            return value
        print("  Invalid input:", error, "(type 'c' to cancel)")
