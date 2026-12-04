# Automated check of summaries, budget checks and month/budget validators.
# Run: python3 tests/check_reports.py
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import storage, transactions as tx, reports as r, validation as v

fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS" if ok else "FAIL"), label, "" if ok else f"got={got!r} want={want!r}")

d = storage.new_data()
add = lambda date, typ, cents, cat: tx.add_transaction(d, date, typ, cents, cat, "")
add("2026-12-01", "income", 150000, "Salary")
add("2026-12-03", "expense", 2550, "food")
add("2026-12-10", "expense", 1450, "FOOD")
add("2026-12-31", "expense", 1000, "Transport")
add("2026-11-30", "expense", 99999, "Food")     # other month
add("2027-01-01", "income", 5000, "Gift")       # other month
s = r.monthly_summary(d["transactions"], "2026-12")
check("income", s["income"], 150000)
check("expenses", s["expense"], 5000)
check("balance", s["balance"], 145000)
check("by category merges case", s["by_category"], {"Food": 4000, "Transport": 1000})
check("month boundaries excluded", r.monthly_summary(d["transactions"], "2026-11")["expense"], 99999)
e = r.monthly_summary(d["transactions"], "2020-01")
check("empty month", (e["income"], e["expense"], e["by_category"]), (0, 0, {}))
check("empty month text", r.format_summary(e), "No transactions recorded for 2020-01.")
check("income only month has no category block", "Expenses by category" in r.format_summary(r.monthly_summary(d["transactions"], "2027-01")), False)
check("summary text has balance", "1,450.00" in r.format_summary(s), True)

def status(spent, limit):
    return r.check_budgets({"Food": spent}, {"Food": limit})[0]["status"]
check("0% ok", status(0, 10000), "ok")
check("79.99% ok", status(7999, 10000), "ok")
check("exactly 80% warning", status(8000, 10000), "warning")
check("exactly 100% warning, not over", status(10000, 10000), "warning")
check("100.01% over", status(10001, 10000), "over")
check("percent whole number", r.check_budgets({"Food": 8999}, {"Food": 10000})[0]["percent"], 89)
rows = r.check_budgets({"Food": 4000, "Fun": 100}, {"food": 5000, "Rent": 70000})
check("rows sorted", [x["category"] for x in rows], ["Food", "Fun", "Rent"])
check("no budget status", rows[1]["status"], "no budget")
check("budget with zero spend", (rows[2]["spent"], rows[2]["status"]), (0, "ok"))
check("budget key case-insensitive", (rows[0]["spent"], rows[0]["limit"]), (4000, 5000))
txt = r.format_budget_report(r.check_budgets({"Food": 11000, "Fun": 9000}, {"Food": 10000, "Fun": 10000}), "2026-12")
check("alert over", "OVER BUDGET: Food is over by 10.00." in txt, True)
check("alert warning", "Warning: Fun has used 90% of its budget." in txt, True)
check("empty report text", "No spending or budgets" in r.format_budget_report([], "2026-12"), True)

for t, want in [("2026-12", "2026-12"), (" 2027-01 ", "2027-01")]:
    check(f"month {t!r}", v.parse_month_or_current(t)[0], want)
check("month blank is current", len(v.parse_month_or_current("")[0]), 7)
for t in ["2026-13", "2026-00", "2026-1", "12-2026", "2026-12-01", "abcd-ef", "٢٠٢٦-١٢"]:
    check(f"month rejects {t!r}", v.parse_month_or_current(t)[0], None)
check("budget remove", v.parse_budget_amount(" R ")[0], "remove")
check("budget amount", v.parse_budget_amount("300.5")[0], 30050)
check("budget zero rejected", v.parse_budget_amount("0")[0], None)

# stricter budget check in storage
import json, tempfile
p = os.path.join(tempfile.mkdtemp(), "t.json")
for name, b in {"zero": {"Food": 0}, "float": {"Food": 1.5}, "bool": {"Food": True}, "negative": {"Food": -5}, "huge": {"Food": 10**15}}.items():
    json.dump({"next_id": 1, "transactions": [], "budgets": b}, open(p, "w"))
    check("storage rejects budget " + name, storage.load_data(p)[1], storage.STATUS_CORRUPT)
json.dump({"next_id": 1, "transactions": [], "budgets": {"Food": 30000}}, open(p, "w"))
check("storage accepts good budget", storage.load_data(p)[1], storage.STATUS_OK)
print("\nFAILURES:", fails)
