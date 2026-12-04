"""Transactions module: add, find and filter transactions.

These functions work on the data dictionary only. They never read input or
print, so they can be tested on their own (see docs/design.md section 3.2).
"""

TYPES = ("income", "expense")


def normalise_category(text):
    """Make 'eating OUT' and 'Eating out' the same category: 'Eating Out'."""
    return " ".join(word[:1].upper() + word[1:].lower() for word in text.split())


def add_transaction(data, date, type_, amount_cents, category, description):
    """Append a new transaction to data and return it. Inputs must already be validated."""
    transaction = {
        "id": data["next_id"],
        "date": date,
        "type": type_,
        "amount_cents": amount_cents,
        "category": normalise_category(category),
        "description": description,
    }
    data["transactions"].append(transaction)
    data["next_id"] += 1
    return transaction


def find_by_id(data, transaction_id):
    """Return the transaction with this id, or None."""
    for transaction in data["transactions"]:
        if transaction["id"] == transaction_id:
            return transaction
    return None


def edit_transaction(data, transaction_id, date=None, type_=None, amount_cents=None,
                     category=None, description=None):
    """Change the given fields of one transaction; None means 'leave as it is'.

    Returns the updated transaction, or None if the id does not exist.
    The id never changes. Inputs must already be validated.
    """
    transaction = find_by_id(data, transaction_id)
    if transaction is None:
        return None
    if date is not None:
        transaction["date"] = date
    if type_ is not None:
        transaction["type"] = type_
    if amount_cents is not None:
        transaction["amount_cents"] = amount_cents
    if category is not None:
        transaction["category"] = normalise_category(category)
    if description is not None:
        transaction["description"] = description
    return transaction


def delete_transaction(data, transaction_id):
    """Remove one transaction. Returns the removed record, or None if the id does not exist.

    next_id is deliberately left alone, so an id is never reused for a different record.
    """
    transaction = find_by_id(data, transaction_id)
    if transaction is None:
        return None
    data["transactions"].remove(transaction)
    return transaction


def filter_transactions(transactions, category=None, type_=None,
                        date_from=None, date_to=None, keyword=None):
    """Return matching transactions sorted by date, then id.

    Any filter left as None (or empty) is ignored. Dates are YYYY-MM-DD text,
    which sorts and compares correctly as plain text.
    """
    result = []
    for t in transactions:
        if category and t["category"].lower() != category.lower():
            continue
        if type_ and t["type"] != type_:
            continue
        if date_from and t["date"] < date_from:
            continue
        if date_to and t["date"] > date_to:
            continue
        if keyword:
            haystack = (t["description"] + " " + t["category"]).lower()
            if keyword.lower() not in haystack:
                continue
        result.append(t)
    return sorted(result, key=lambda t: (t["date"], t["id"]))
