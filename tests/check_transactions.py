# Automated check of transactions.py and reports.py. Run: python3 tests/check_transactions.py
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import storage, transactions as tx, reports

fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS" if ok else "FAIL"), label, "" if ok else f"got={got!r} want={want!r}")

d = storage.new_data()
a = tx.add_transaction(d, "2026-12-01", "income", 150000, "salary", "December pay")
b = tx.add_transaction(d, "2026-12-03", "expense", 2550, "FOOD", "Lunch with team")
c = tx.add_transaction(d, "2026-11-20", "expense", 99999, "eating  out", "")
check("ids increase", [a["id"], b["id"], c["id"], d["next_id"]], [1, 2, 3, 4])
check("category normalised", [a["category"], b["category"], c["category"]], ["Salary", "Food", "Eating Out"])
check("find existing", tx.find_by_id(d, 2)["description"], "Lunch with team")
check("find missing", tx.find_by_id(d, 99), None)

T = d["transactions"]
ids = lambda r: [t["id"] for t in r]
check("no filter sorted by date", ids(tx.filter_transactions(T)), [3, 1, 2])
check("category case-insensitive", ids(tx.filter_transactions(T, category="food")), [2])
check("type", ids(tx.filter_transactions(T, type_="expense")), [3, 2])
check("date_from inclusive", ids(tx.filter_transactions(T, date_from="2026-12-01")), [1, 2])
check("date_to inclusive", ids(tx.filter_transactions(T, date_to="2026-12-01")), [3, 1])
check("range", ids(tx.filter_transactions(T, date_from="2026-12-02", date_to="2026-12-31")), [2])
check("keyword in description", ids(tx.filter_transactions(T, keyword="LUNCH")), [2])
check("keyword in category", ids(tx.filter_transactions(T, keyword="salary")), [1])
check("combined", ids(tx.filter_transactions(T, type_="expense", date_from="2026-12-01")), [2])
check("no match", ids(tx.filter_transactions(T, category="Rent")), [])
check("empty strings ignored", ids(tx.filter_transactions(T, category="", keyword="")), [3, 1, 2])

for cents, want in [(0,"0.00"),(5,"0.05"),(100,"1.00"),(123456789,"1,234,567.89"),(-2550,"-25.50")]:
    check(f"money {cents}", reports.format_money(cents), want)
check("empty table", reports.format_table([]), "No transactions found.")
tbl = reports.format_table(tx.filter_transactions(T))
check("table totals", tbl.splitlines()[-1], "3 shown | income 1,500.00 | expenses 1,025.49 | balance 474.51")
evil = {"id":1,"date":"2026-01-01","type":"income","amount_cents":1,"category":"A\x1b[2J","description":"x\x07y"}
check("control chars not printed", "\x1b" in reports.format_table([evil]) or "\x07" in reports.format_table([evil]), False)
print("\nFAILURES:", fails)
