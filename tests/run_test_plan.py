# Replays every case in docs/testing.md section 4 against the real program, in a temporary copy
# (your data/ folder is never touched). Run: python3 tests/run_test_plan.py   (add -v to see output of failures)
# This is a regression aid. The manual run recorded in docs/testing.md is still your evidence.
import os, sys, json, shutil, subprocess, tempfile
sys.path.insert(0, os.path.dirname(__file__))
from test_cases import CASES
PROJ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

DATASET_A = json.load(open(os.path.join(PROJ, "tests", "dataset_a.json")))

def setup(kind, root):
    dp = os.path.join(root, "data", "transactions.json")
    if os.path.exists(dp): os.remove(dp)
    if kind == "A": json.dump(DATASET_A, open(dp, "w"), indent=2)
    elif kind == "corrupt_json": open(dp, "w").write("{this is not json")
    elif kind == "corrupt_content":
        bad = json.loads(json.dumps(DATASET_A)); bad["transactions"][1]["amount_cents"] = -2550
        json.dump(bad, open(dp, "w"))

def run_case(c):
    root = tempfile.mkdtemp(); shutil.copytree(f"{PROJ}/src", f"{root}/src", ignore=shutil.ignore_patterns("__pycache__")); os.makedirs(f"{root}/data")
    setup(c["setup"], root)
    out = ""
    for i, lines in enumerate(c["sessions"] or [[]]):
        lines = [str(x) for x in lines]
        if not c["eof"]: lines.append("8")
        out = subprocess.run([sys.executable, "src/main.py"], cwd=root, input="\n".join(lines) + ("\n" if lines else ""),
                             capture_output=True, text=True, timeout=20).stdout
    problems = [f"missing {e!r}" for e in c["expect"] if e not in out] + [f"unexpected {a!r}" for a in c["absent"] if a in out]
    fc = c["filecheck"]
    if fc == "corrupt_kept":
        if not os.path.exists(f"{root}/data/transactions.json.corrupt"): problems.append("no .corrupt file")
    elif fc:
        if not fc(json.load(open(f"{root}/data/transactions.json"))): problems.append("file check failed")
    return problems, out

if __name__ == "__main__":
    bad = 0
    for c in CASES:
        p, out = run_case(c)
        bad += bool(p)
        print(("PASS" if not p else "FAIL"), c["id"], c["what"], p or "")
        if p and "-v" in sys.argv: print(out)
    print(f"\n{len(CASES)} cases, {bad} problems")
    sys.exit(1 if bad else 0)
