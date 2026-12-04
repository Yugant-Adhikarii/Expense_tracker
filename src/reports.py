"""Reports module: formatting and (later) summaries.

Everything here returns text; main.py decides when to print it.
"""


def format_money(cents):
    """1234567 -> '12,345.67'; negative values keep their sign."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}{cents // 100:,}.{cents % 100:02d}"


def _safe(text):
    """Drop control characters before printing, in case the data file was edited by hand."""
    return "".join(ch for ch in text if ch.isprintable())


def format_table(transactions):
    """Return the transactions as an aligned text table with totals."""
    if not transactions:
        return "No transactions found."

    header = f"{'ID':>4}  {'Date':<10}  {'Type':<7}  {'Amount':>14}  {'Category':<18}  Description"
    lines = [header, "-" * len(header)]
    income = expense = 0
    for t in transactions:
        description = _safe(t["description"])
        if len(description) > 30:
            description = description[:27] + "..."
        category = _safe(t["category"])[:18]
        lines.append(
            f"{t['id']:>4}  {t['date']:<10}  {t['type']:<7}  "
            f"{format_money(t['amount_cents']):>14}  {category:<18}  {description}"
        )
        if t["type"] == "income":
            income += t["amount_cents"]
        else:
            expense += t["amount_cents"]
    lines.append("-" * len(header))
    lines.append(f"{len(transactions)} shown | income {format_money(income)} | "
                 f"expenses {format_money(expense)} | balance {format_money(income - expense)}")
    return "\n".join(lines)
