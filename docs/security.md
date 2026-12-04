# Security and Vulnerability Considerations

## 1. Scope and what needs protecting
The program is a single-user, offline command-line tool. It has no network access, no accounts and no external packages. The things worth protecting are:

| Asset | Why it matters | Property to protect |
|---|---|---|
| `data/transactions.json` | Personal financial records | **Confidentiality** (other users cannot read it), **integrity** (not silently corrupted), **availability** (not lost) |
| The running program | Used by one person at a keyboard | Must not crash, hang or misbehave on bad input or a bad file |
| The user's terminal | Text from the file is printed to the screen | Must not be controllable by data (escape sequences) |
| Other files on the computer | The program writes files | Must not be overwritten by accident or by a planted link |

**Who or what could cause harm:** the user making a typing mistake; a data file damaged by a crash, power cut or hand-editing; another user or program on the same computer that can reach the project folder; a data file supplied from outside (for example copied from another machine) that contains hostile content.

## 2. Risk register
Risk IDs are used in the evidence column and in `tests/check_security.py`.
Weakness numbers (CWE) are from MITRE's Common Weakness Enumeration.

| ID | Risk | How it could happen | Impact | Mitigation in the code | Evidence |
|---|---|---|---|---|---|
| R1 | Invalid or hostile input (CWE-20) | Letters, negatives, huge values, impossible dates, Ctrl+C or Ctrl+D at a prompt | Crash, wrong totals, bad data stored | Every input goes through `validation.py` before use. Amounts accepted only as `[0-9]` digits with at most 2 decimals, between 0.01 and 1,000,000,000.00. Dates must be real calendar dates. Ctrl+C / Ctrl+D are caught in `read_line` | TC08-TC16, `check_security.py` |
| R2 | Terminal escape sequences (CWE-150) | Text containing `ESC[2J`, bell or right-to-left override typed in, or planted in the data file | Screen cleared or spoofed, misleading output | Text is cleaned with `str.isprintable()` on input (`parse_text`) and again before printing (`reports._safe`), so data from a hand-edited file is also made safe | SEC-1, `check_security.py` |
| R3 | Tampered or damaged data file | File edited by hand, truncated, wrong file copied in | Wrong figures or crashes | `storage._is_valid_structure` checks every field: types, `income`/`expense`, amount range, real date, non-empty category, unique ids, `next_id` consistency, budget values. A file that fails is moved to `transactions.json.corrupt` (never overwritten) and the program starts empty with a warning | TC38-TC39, `check_security.py` |
| R4 | Data loss during saving | Crash or power cut while writing | Half-written, unusable file | Save writes a temporary file, flushes it to disk (`fsync`), then swaps it in with the atomic `os.replace`. The old file stays intact until the swap | `check_security.py` |
| R5 | Screen and file disagree after a failed save | Disk full, read-only folder | User believes data is saved | `main.save_or_rollback` restores a snapshot of the data when saving fails, and tells the user the change was not applied | `check_security.py` (simulated full disk) |
| R6 | Hostile file causes crash or exhaustion (CWE-400) | JSON nested 100,000 levels deep, a 5,000-digit number, `NaN`, a file of hundreds of MB | Program crash or memory exhaustion | File size capped at 10 MB before reading. `RecursionError` and `ValueError` are caught on load, and anything unusable is treated as a corrupt file | SEC-6, `check_security.py` |
| R7 | Other users can read the finances (CWE-732) | Data file created with the default mode 644 | Privacy breach on shared computers | The data file is created with owner-only permissions (mode 600) | SEC-3, `check_security.py` |
| R8 | Planted link redirects the write (CWE-59) | Attacker creates a symbolic link named `transactions.json.tmp` pointing at another file; the program would overwrite that file | Unrelated file destroyed | A leftover temp name is removed first (this deletes the link, not its target), and the new temp file is created with `O_EXCL` and `O_NOFOLLOW`, which fail rather than follow a link | SEC-4, `check_security.py` |
| R9 | Accidental destructive action | Wrong ID typed on edit or delete | Records lost or changed | The record is shown first and a `y/n` confirmation is needed; anything but `y` cancels. IDs are never reused, so an old ID cannot silently point at a new record | TC25-TC35 |
| R10 | Money rounding errors | Using floating-point for currency (0.1 + 0.2 = 0.30000000000000004) | Wrong balances | All money is stored as integer cents and formatted only for display | `check_security.py`, `check_reports.py` |
| R11 | Code injection and unsafe functions (CWE-502, CWE-22) | `eval`, `exec`, `pickle`, shell commands, or user-supplied file paths | Arbitrary code run or arbitrary file access | None of these are used. Data is plain JSON. The data file path is a fixed constant in `main.py`, never typed by the user. Free text is stored as text and never interpreted, so SQL-like or script-like text is harmless | `check_security.py` (source scan) |
| R12 | Third-party dependency risk | Vulnerable or malicious package | Supply-chain compromise | No third-party packages. Only the Python standard library is imported | `check_security.py` (import scan) |
| R13 | Oversized input | Pasting megabytes into a prompt | Slowness or memory use | Each line read is cut to 200 characters; text fields are limited to 60 characters | SEC-2, `check_security.py` |
| R14 | Display cannot show some characters | Redirected output, older Windows code pages, or text in another script (for example Nepali) | Program crashes with `UnicodeEncodeError` | `main.make_console_safe()` makes characters the display cannot show appear as `?` instead of raising an error | `check_security.py` |
| R15 | Editors on Windows change the file format | Notepad adds a hidden BOM marker or CRLF line endings when the data file is edited by hand | A valid file is rejected as corrupt | The file is read as `utf-8-sig`, which accepts a BOM; CRLF is accepted. Files in other encodings (for example UTF-16) are rejected cleanly | `check_security.py` |

## 3. Vulnerabilities I found in my own code during this review
I tested the first version of `storage.py` against hostile files before writing the mitigations above. It had four real weaknesses, all now fixed:

| # | Finding | Proof (before the fix) | Fix |
|---|---|---|---|
| V1 | A file nested very deeply crashed the program with an uncaught `RecursionError` | `[` repeated 100,000 times, then `]` repeated 100,000 times, loaded → crash | Catch `RecursionError`; treat the file as corrupt |
| V2 | No limit on file size | A 12 MB file was read entirely into memory | `MAX_FILE_BYTES` (10 MB) checked before reading |
| V3 | Saved data file was world-readable | Mode `0o644` after saving | File created with mode 600 via `os.open(..., 0o600)` |
| V4 | A symbolic link at `transactions.json.tmp` was followed, so a different file was overwritten with the program's JSON | Planted link to `victim.txt`; after a save, `victim.txt` contained the JSON | Remove stale temp name first; open with `O_EXCL` and `O_NOFOLLOW` |

A Windows-compatibility review (simulated on Linux; not run on a real Windows machine) found two more:

| # | Finding | Proof (before the fix) | Fix |
|---|---|---|---|
| V5 | The program crashed if the display could not show a character | With output encoding `ascii` or `cp1252` and a Nepali description in the data file: `UnicodeEncodeError` | `make_console_safe()` in `main.py` shows unsupported characters as `?` |
| V6 | A data file saved by older Windows Notepad (which adds a BOM marker) was rejected as corrupt | A valid file with a BOM loaded as `corrupt` | File read with `utf-8-sig` |

These are also defects for the testing log: add them to `docs/testing.md` section 7 as defects 2 to 7 (found by security and Windows review, retested with `tests/check_security.py`).

## 4. Secure coding practices used
- **Validate first, then store.** No unchecked value reaches the list or the file; one module (`validation.py`) does all the checking so there is one place to review.
- **Allow-list, not block-list.** Amounts and dates must match a strict pattern made of `[0-9]` only. The first version used `\d`, which also accepts digits from other scripts; this was found by testing and fixed (defect 1).
- **Fail safely.** Errors in file access are caught; the program reports and carries on with the data it already has instead of crashing or half-saving.
- **Least privilege.** The data file is private to its owner; the program only ever touches its own data folder.
- **Separation of duties.** Only `validation.py` reads input and only `storage.py` touches files, which keeps the sensitive parts small and testable.
- **Never trust the file.** Data loaded from disk is checked as strictly as data typed in, and cleaned again before display.
- **No dynamic code.** No `eval`, `exec`, `pickle`, shell calls or dynamic imports; verified by an automated source scan.
- **Minimal dependencies.** Standard library only.

## 5. Residual risks (what is not solved) and why that is acceptable
| Residual risk | Explanation | Possible future improvement |
|---|---|---|
| Data file is not encrypted | Anyone with access to the user's account, or the disk, can read it. Owner-only permissions protect against other users only | Encrypt with a key derived from a password; needs key management, which is beyond this module |
| No login or password | Anyone using the computer session can run the program | Add a start-up password (stored as a salted hash) |
| Two copies running at once | There is no file locking, so the last save wins and an earlier change could be lost | File lock, or reload before saving |
| File mode 600 is not enforced on Windows | Windows uses its own permission system; Python's mode bits have little effect there | Use Windows ACLs |
| Only one backup (the `.corrupt` copy) | A valid but wrong change (for example a mistaken delete that was confirmed) cannot be undone | Keep dated backups before each save |
| The whole file is held in memory | Fine for personal use; the 10 MB cap bounds it | Use a database if usage grew |
| Look-alike characters | Printable Unicode such as Cyrillic letters that look like Latin ones is allowed in category names | Restrict categories to a safer character set |

## 6. Manual security checks (to run and record)
Run these yourself and save a screenshot of each result in `tests/evidence/` (for example `SEC-1.png`). Use start state **A** from `docs/testing.md` section 3 unless stated.

| ID | Risk | Steps | Expected result | Actual | Pass/Fail |
|---|---|---|---|---|---|
| SEC-1 | R2 | Open `data/transactions.json` in a text editor. In transaction 2 change `"description": "Lunch"` to `"description": "x\u001b[2Jy"` and save. Run the program, choose `2`, press Enter for every filter | Row 2 shows `x[2Jy`; the screen is **not** cleared | | |
| SEC-2 | R1, R13 | Menu `1`, date Enter, type `2`, amount `5`, category `food`, then paste a description of 5,000 letters (for example copy a long line several times) | `Description must be 60 characters or fewer.` and no crash or freeze | | |
| SEC-3 | R7 | Linux/macOS only. Add any transaction, then in a terminal run `ls -l data/transactions.json` | Permissions show `-rw-------` | | |
| SEC-4 | R8 | Linux/macOS only. Run `echo KEEP > precious.txt` then `ln -s "$PWD/precious.txt" data/transactions.json.tmp`. Add any transaction in the program. Then run `cat precious.txt` | The transaction is saved, and `precious.txt` still contains only `KEEP` | | |
| SEC-5 | R1 | Start adding a transaction and press Ctrl+C at the Amount prompt; then press Ctrl+C at the main menu | First: `Cancelled.` and back to the menu. Second: the program exits with `Goodbye.`; no traceback | | |
| SEC-6 | R6 | In a terminal run `python3 -c "print('['*100000+']'*100000)" > data/transactions.json`, then start the program | Warning that the file could not be read; program starts empty; `data/transactions.json.corrupt` exists; no traceback | | |

## 7. Automated evidence
`python3 tests/check_security.py` runs 48 checks covering R1 to R8 and R10 to R15: hostile files, tampered values, permissions, planted link, failed save and rollback, escape sequences, input limits, and a scan of the source code. It prints `FAILURES: 0` when everything passes.

## 8. Evaluation
The biggest lesson was that the first working version of the storage code looked safe but was not: three of the four weaknesses were found only by deliberately attacking it. Writing the hostile cases first, then fixing the code until they passed, is the pattern I would repeat. The mitigations are proportionate to a single-user local program; the largest remaining gap is encryption at rest, which I chose not to add because correct key handling would take more effort and add more risk than the data in this project justifies.
*(Edit this section in your own words after you have run section 6.)*

## 9. References
MITRE (n.d.) *Common Weakness Enumeration*, entries CWE-20, CWE-22, CWE-59, CWE-150, CWE-400, CWE-502 and CWE-732. Available at: https://cwe.mitre.org/ (Accessed: *add date you read it*).
