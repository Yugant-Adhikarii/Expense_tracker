# Quick automated check of validation.py and storage.py. Run: python3 tests/check_storage_validation.py
# Supplements the manual test plan in docs/testing.md.
import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import validation as v, storage as s

fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS" if ok else "FAIL"), label, "" if ok else f"got={got!r} want={want!r}")

# amounts
for t, want in [("12",1200),("12.5",1250),("12.50",1250),("0.01",1),(" 7.05 ",705),("1000000000.00",10**11)]:
    check(f"amount {t!r}", v.parse_amount(t)[0], want)
for t in ["", "0", "0.00", "-5", "abc", "12.345", "1e5", "12,50", "+5", "١٢", "1000000000.01", "9"*13, "5."]:
    check(f"amount rejects {t!r}", v.parse_amount(t)[0], None)
# dates
check("date ok", v.parse_date("2026-12-04")[0], "2026-12-04")
check("leap day ok", v.parse_date("2028-02-29")[0], "2028-02-29")
for t in ["", "2026-02-30", "2026-1-5", "04-12-2026", "2026/12/04", "2027-02-29", "abcd-ef-gh"]:
    check(f"date rejects {t!r}", v.parse_date(t)[0], None)
# text
check("text ok", v.parse_text("  Food ")[0], "Food")
check("text strips control chars", v.parse_text("Fo\x1b[31mod")[0], "Fo[31mod")
check("text empty", v.parse_text("   ")[0], None)
check("text too long", v.parse_text("x"*61)[0], None)

# storage
d = tempfile.mkdtemp(); p = os.path.join(d, "sub", "t.json")
data, st = s.load_data(p); check("missing file", st, s.STATUS_MISSING)
data["transactions"].append({"id":1,"date":"2026-12-01","type":"income","amount_cents":150000,"category":"Salary","description":"Pay"})
data["next_id"] = 2
check("save ok", s.save_data(p, data), True)
check("no temp left", os.path.exists(p+".tmp"), False)
back, st = s.load_data(p); check("round trip", (back, st), (data, s.STATUS_OK))
# corrupt: bad JSON
open(p,"w").write("{not json"); _, st = s.load_data(p)
check("bad json", st, s.STATUS_CORRUPT); check("kept copy", os.path.exists(p+".corrupt"), True)
# corrupt: valid JSON, wrong content
bad_cases = {
 "list": [], "neg amount": {"next_id":2,"budgets":{},"transactions":[{"id":1,"date":"x","type":"income","amount_cents":-5,"category":"a","description":"b"}]},
 "bad type": {"next_id":2,"budgets":{},"transactions":[{"id":1,"date":"x","type":"gift","amount_cents":5,"category":"a","description":"b"}]},
 "dup id": {"next_id":3,"budgets":{},"transactions":[{"id":1,"date":"x","type":"income","amount_cents":5,"category":"a","description":"b"}]*2},
 "bool amount": {"next_id":2,"budgets":{},"transactions":[{"id":1,"date":"x","type":"income","amount_cents":True,"category":"a","description":"b"}]},
 "id>=next_id": {"next_id":1,"budgets":{},"transactions":[{"id":1,"date":"x","type":"income","amount_cents":5,"category":"a","description":"b"}]},
 "float budget": {"next_id":1,"budgets":{"Food":1.5},"transactions":[]},
}
for name, obj in bad_cases.items():
    json.dump(obj, open(p,"w")); check("wrong content: "+name, s.load_data(p)[1], s.STATUS_CORRUPT)
# binary garbage
open(p,"wb").write(b"\xff\xfe\x00bad"); check("binary garbage", s.load_data(p)[1], s.STATUS_CORRUPT)
# unwritable location
# A folder cannot be created inside a regular file, on any operating system.
blocker = os.path.join(d, "a_file.txt"); open(blocker, "w").close()
check("save to bad path", s.save_data(os.path.join(blocker, "sub", "t.json"), data), False)
print("\nFAILURES:", fails)
