# Automated check of edit/delete logic and the new validators. Run: python3 tests/check_edit_delete.py
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import storage, transactions as tx, validation as v

fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS" if ok else "FAIL"), label, "" if ok else f"got={got!r} want={want!r}")

d = storage.new_data()
tx.add_transaction(d, "2026-12-01", "income", 150000, "salary", "Pay")
tx.add_transaction(d, "2026-12-03", "expense", 2550, "food", "Lunch")

# edit
r = tx.edit_transaction(d, 2, amount_cents=3000)
check("edit amount only", (r["amount_cents"], r["category"], r["description"], r["id"]), (3000, "Food", "Lunch", 2))
r = tx.edit_transaction(d, 2, category="eating OUT", date="2026-12-05", type_="income", description="")
check("edit many fields", (r["category"], r["date"], r["type"], r["description"]), ("Eating Out", "2026-12-05", "income", ""))
check("edit nothing keeps record", tx.edit_transaction(d, 1)["amount_cents"], 150000)
check("edit missing id", tx.edit_transaction(d, 99, amount_cents=5), None)
check("edit does not touch others", d["transactions"][0]["category"], "Salary")

# delete
check("delete missing id", tx.delete_transaction(d, 99), None)
check("nothing removed by miss", len(d["transactions"]), 2)
removed = tx.delete_transaction(d, 1)
check("delete returns record", removed["id"], 1)
check("record gone", tx.find_by_id(d, 1), None)
check("next_id never reused", d["next_id"], 3)
n = tx.add_transaction(d, "2026-12-06", "expense", 100, "x", "")
check("new id after delete is 3", n["id"], 3)

# validators
for t, want in [("1", 1), (" 42 ", 42), ("999999999", 999999999)]:
    check(f"id {t!r}", v.parse_id(t)[0], want)
for t in ["", "0", "-1", "1.5", "abc", "1000000000", "١", "1 2"]:
    check(f"id rejects {t!r}", v.parse_id(t)[0], None)
for t, want in [("y", True), ("YES", True), (" n ", False), ("No", False)]:
    check(f"yes/no {t!r}", v.parse_yes_no(t)[0], want)
for t in ["", "maybe", "yy", "1"]:
    check(f"yes/no rejects {t!r}", v.parse_yes_no(t)[0], None)
print("\nFAILURES:", fails)
