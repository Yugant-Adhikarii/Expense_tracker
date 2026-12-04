# Automated security checks. Run: python3 tests/check_security.py
# Evidence for docs/security.md. Each check names the risk ID (R1, R2, ...) it supports.
import ast, builtins, io, os, re, sys, tempfile, contextlib
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src")
sys.path.insert(0, SRC)
import storage, validation, reports

fails = 0
def check(label, got, want):
    global fails
    ok = got == want
    fails += not ok
    print(("PASS" if ok else "FAIL"), label, "" if ok else f"got={got!r} want={want!r}")

d = tempfile.mkdtemp(); p = os.path.join(d, "t.json")
def status_of(text):
    open(p, "w").write(text)
    try:
        return storage.load_data(p)[1]
    except BaseException as e:                       # a crash is exactly what we are testing for
        return "CRASH " + type(e).__name__
    finally:
        for f in os.listdir(d):
            if f != "t.json": os.remove(os.path.join(d, f))

C = storage.STATUS_CORRUPT
good_tx = '{"id":1,"date":"2026-01-01","type":"income","amount_cents":1,"category":"a","description":"b"}'
# R6: hostile data file must never crash the program
check("R6 deeply nested JSON", status_of("[" * 100000 + "]" * 100000), C)
check("R6 5000-digit number", status_of('{"next_id":1,"budgets":{},"transactions":[],"x":' + "9" * 5000 + "}"), C)
check("R6 NaN amount", status_of('{"next_id":2,"budgets":{},"transactions":[' + good_tx.replace('"amount_cents":1', '"amount_cents":NaN') + ']}'), C)
check("R6 file over size limit", status_of('{"next_id":1,"budgets":{},"transactions":[],"pad":"' + "a" * (storage.MAX_FILE_BYTES + 10) + '"}'), C)
check("R6 empty file", status_of(""), C)
check("R6 file is a JSON string", status_of('"hello"'), C)
# R3: tampered values
for name, tx in {"bad date": good_tx.replace("2026-01-01", "2026-02-30"), "id above next_id": good_tx.replace('"id":1', '"id":9'),
                 "empty category": good_tx.replace('"a"', '" "'), "type not income/expense": good_tx.replace("income", "refund"),
                 "amount over limit": good_tx.replace('"amount_cents":1', '"amount_cents":' + str(validation.MAX_AMOUNT_CENTS + 1)),
                 "description is number": good_tx.replace('"b"', "5")}.items():
    check("R3 tampered: " + name, status_of('{"next_id":2,"budgets":{},"transactions":[' + tx + ']}'), C)
check("R3 untampered file loads", status_of('{"next_id":2,"budgets":{},"transactions":[' + good_tx + ']}'), storage.STATUS_OK)
check("R3 corrupt file is kept, not overwritten", (open(p, "w").write("junk"), storage.load_data(p), os.path.exists(p + ".corrupt"))[2], True)
os.remove(p + ".corrupt")

# R7: owner-only permissions (Linux/macOS)
if os.name == "posix":
    storage.save_data(p, storage.new_data())
    check("R7 data file mode is 600", oct(os.stat(p).st_mode & 0o777), "0o600")
    # R8: a planted symlink at the temp name must not be followed
    victim = os.path.join(d, "victim.txt"); open(victim, "w").write("PRECIOUS")
    os.symlink(victim, p + ".tmp")
    check("R8 save succeeds despite planted link", storage.save_data(p, storage.new_data()), True)
    check("R8 link target untouched", open(victim).read(), "PRECIOUS")
    check("R8 data file mode still 600", oct(os.stat(p).st_mode & 0o777), "0o600")
    check("R8 no temp file left", os.path.lexists(p + ".tmp"), False)
else:
    print("SKIP R7/R8 (permission checks are for Linux/macOS)")

# R4/R5: failed save reports failure and leaves the old file alone
storage.save_data(p, storage.new_data()); before = open(p).read()
check("R4 unserialisable data -> False", storage.save_data(p, {"x": object()}), False)
check("R4 old file intact after failed save", open(p).read(), before)
check("R4 no temp file left after failure", os.path.lexists(p + ".tmp"), False)

orig = builtins.input
# R5: when saving fails, the in-memory data is rolled back so screen and file agree
import main
def scripted(*answers):
    it = iter(answers)
    return lambda prompt="": next(it)
data = storage.new_data()
storage.save_data(p, data)
main.DATA_PATH = p
real_save = main.save_data
builtins.input = scripted("2026-12-15", "2", "5", "food", "lunch")
main.save_data = lambda path, d: False                       # simulate a full disk
with contextlib.redirect_stdout(io.StringIO()) as out:
    main.add_flow(data)
check("R5 failed save: record not kept in memory", (data["transactions"], data["next_id"]), ([], 1))
check("R5 failed save: user is told", "NOT applied" in out.getvalue(), True)
builtins.input = scripted("2026-12-15", "2", "5", "food", "lunch")
main.save_data = real_save                                   # disk works again
with contextlib.redirect_stdout(io.StringIO()):
    main.add_flow(data)
check("R5 later save works and gets id 1", [t["id"] for t in data["transactions"]], [1])
check("R5 file matches memory", storage.load_data(p)[0], data)
builtins.input = orig

# R1/R2/R13: input limits and control characters
check("R2 escape codes stripped from text", validation.parse_text("a\x1b[2Jb\x07c")[0], "a[2Jbc")
check("R2 bidi override stripped", validation.parse_text("abc‮def")[0], "abcdef")
check("R2 newline/tab stripped", validation.parse_text("a\nb\tc")[0], "abc")
rec = {"id": 1, "date": "2026-01-01", "type": "income", "amount_cents": 1, "category": "A\x1b[2J", "description": "x\x07‮y"}
shown = reports.format_table([rec])
check("R2 hand-edited file cannot inject escapes on screen", any(ch in shown for ch in "\x1b\x07‮"), False)
builtins.input = lambda prompt="": "a" * 5000
check("R13 oversized line truncated", len(validation.read_line("")), validation.MAX_INPUT_LENGTH)
def eof(prompt=""): raise EOFError
def ctrl_c(prompt=""): raise KeyboardInterrupt
for name, fn in (("Ctrl+D", eof), ("Ctrl+C", ctrl_c)):
    builtins.input = fn
    with contextlib.redirect_stdout(io.StringIO()):
        r = validation.read_line("")
    check(f"R1 {name} handled without crash", r, None)
builtins.input = orig
check("R1 SQL-looking text kept as plain text", validation.parse_text("x'; DROP TABLE users;--")[0], "x'; DROP TABLE users;--")
check("R10 no float arithmetic on money", validation.parse_amount("0.1")[0] + validation.parse_amount("0.2")[0], 30)

# R14: a console that cannot show some characters must not crash the program
import json, shutil, subprocess
def run_with_encoding(src_dir, encoding):
    """Run a copy of the program, next to Devanagari/accented sample data, with a limited output encoding."""
    work = tempfile.mkdtemp(); os.makedirs(os.path.join(work, "data"))
    shutil.copytree(src_dir, os.path.join(work, "src"), ignore=shutil.ignore_patterns("__pycache__"))
    with open(os.path.join(work, "data", "transactions.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "next_id": 2, "budgets": {}, "transactions": [
            {"id": 1, "date": "2026-12-01", "type": "expense", "amount_cents": 500,
             "category": "Caf\u00e9", "description": "\u0928\u092e\u0938\u094d\u0924\u0947"}]}, f)
    return subprocess.run([sys.executable, os.path.join(work, "src", "main.py")], input="2\n\n\n\n\n\n8\n",
                          env=dict(os.environ, PYTHONIOENCODING=encoding), cwd=work, capture_output=True,
                          text=True, encoding="utf-8", errors="replace")
for encoding in ("ascii", "cp1252"):
    run = run_with_encoding(SRC, encoding)
    check(f"R14 {encoding} output: exits cleanly", (run.returncode, "Traceback" in run.stderr), (0, False))
    check(f"R14 {encoding} output: record still listed", "Goodbye." in run.stdout and "1 shown" in run.stdout, True)

# R15: files saved by Windows editors (BOM marker, CRLF line endings) must still load
good_file = json.dumps({"version": 1, "next_id": 2, "budgets": {}, "transactions": [json.loads(good_tx)]}, indent=2)
def load_bytes(raw):
    open(p, "wb").write(raw)
    return storage.load_data(p)[1]
check("R15 file with BOM loads", load_bytes(b"\xef\xbb\xbf" + good_file.encode()), storage.STATUS_OK)
check("R15 file with CRLF line endings loads", load_bytes(good_file.replace("\n", "\r\n").encode()), storage.STATUS_OK)
check("R15 BOM + CRLF loads", load_bytes(b"\xef\xbb\xbf" + good_file.replace("\n", "\r\n").encode()), storage.STATUS_OK)
check("R15 UTF-16 file rejected cleanly", load_bytes(good_file.encode("utf-16")), C)

# R11/R12: static scan of the source code
src_files = [f for f in os.listdir(SRC) if f.endswith(".py")]
text = {f: open(os.path.join(SRC, f)).read() for f in src_files}
banned = r"(?<![\w.])(eval|exec|compile|__import__)\(|\bpickle\b|\bmarshal\b|\bsubprocess\b|os\.system|os\.popen|shell\s*=\s*True|\byaml\.load\b"
check("R11 no eval/exec/pickle/shell calls", [f for f, t in text.items() if re.search(banned, t)], [])
check("R11 input() used only in validation.py", sorted(f for f, t in text.items() if re.search(r"(?<![\w.])input\(", t)), ["validation.py"])
check("R11 open() used only in storage.py (the only file access)", sorted(f for f, t in text.items() if re.search(r"(?<![\w.])open\(", t)), ["storage.py"])
local = {f[:-3] for f in src_files}
third_party = set()
for f, t in text.items():
    for node in ast.walk(ast.parse(t)):
        names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) else []
        for n in names:
            top = n.split(".")[0]
            if top not in local and top not in sys.stdlib_module_names: third_party.add(top)
check("R12 only standard-library imports", sorted(third_party), [])
check("R11 data path is fixed, not typed by the user", 'DATA_PATH = os.path.join(' in text["main.py"] and "DATA_PATH" not in text["validation.py"], True)
print("\nFAILURES:", fails)
