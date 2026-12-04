"""Reports module: summaries, budget checks and text formatting.

Calculation functions return plain data; format_* functions return text.
main.py decides when to print. Design reference: docs/design.md section 5.3.
"""

from transactions import normalise_category

WARNING_PERCENT = 80      # warn when this share of a budget is used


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


def monthly_summary(transactions, month):
    """Totals for one month ('YYYY-MM'). Spending per category counts expenses only."""
    income = expense = 0
    by_category = {}
    for t in transactions:
        if t["date"][:7] != month:
            continue
        if t["type"] == "income":
            income += t["amount_cents"]
        else:
            expense += t["amount_cents"]
            name = normalise_category(t["category"])
            by_category[name] = by_category.get(name, 0) + t["amount_cents"]
    return {"month": month, "income": income, "expense": expense,
            "balance": income - expense, "by_category": by_category}


def check_budgets(by_category, budgets):
    """Compare spending with budgets. Returns one row per category, sorted by name.

    Status is 'over' (spent > budget), 'warning' (80% or more used), 'ok',
    or 'no budget'. Whole-number maths is used so the 80% boundary is exact.
    """
    limits = {normalise_category(name): cents for name, cents in budgets.items()}
    rows = []
    for category in sorted(set(by_category) | set(limits)):
        spent = by_category.get(category, 0)
        limit = limits.get(category)
        if limit is None:
            status, percent = "no budget", None
        else:
            percent = spent * 100 // limit
            if spent > limit:
                status = "over"
            elif spent * 100 >= limit * WARNING_PERCENT:
                status = "warning"
            else:
                status = "ok"
        rows.append({"category": category, "spent": spent, "limit": limit,
                     "percent": percent, "status": status})
    return rows


def format_summary(summary):
    """Text for the monthly summary screen."""
    month = summary["month"]
    if summary["income"] == 0 and summary["expense"] == 0:
        return f"No transactions recorded for {month}."

    lines = [f"Summary for {month}",
             f"  Income:   {format_money(summary['income']):>14}",
             f"  Expenses: {format_money(summary['expense']):>14}",
             f"  Balance:  {format_money(summary['balance']):>14}"]
    if summary["by_category"]:
        lines += ["", "Expenses by category",
                  f"  {'Category':<20} {'Amount':>14} {'Share':>7}"]
        ranked = sorted(summary["by_category"].items(), key=lambda item: (-item[1], item[0]))
        for category, cents in ranked:
            share = cents * 100 / summary["expense"]
            lines.append(f"  {_safe(category)[:20]:<20} {format_money(cents):>14} {share:>6.1f}%")
    return "\n".join(lines)


def format_budget_report(rows, month):
    """Text for the category spending and budget check screen."""
    if not rows:
        return f"No spending or budgets for {month}. Use option 7 to set a budget."

    lines = [f"Spending against budgets for {month}",
             f"  {'Category':<18} {'Spent':>12} {'Budget':>12} {'Used':>6}  Status"]
    alerts = []
    for r in rows:
        name = _safe(r["category"])[:18]
        if r["limit"] is None:
            budget, used, status = "-", "-", "no budget set"
        else:
            budget, used = format_money(r["limit"]), f"{r['percent']}%"
            if r["status"] == "over":
                status = f"OVER by {format_money(r['spent'] - r['limit'])}"
                alerts.append(f"OVER BUDGET: {name} is over by {format_money(r['spent'] - r['limit'])}.")
            elif r["status"] == "warning":
                status = f"warning ({WARNING_PERCENT}%+ used)"
                alerts.append(f"Warning: {name} has used {r['percent']}% of its budget.")
            else:
                status = "ok"
        lines.append(f"  {name:<18} {format_money(r['spent']):>12} {budget:>12} {used:>6}  {status}")
    if alerts:
        lines += [""] + alerts
    return "\n".join(lines)
