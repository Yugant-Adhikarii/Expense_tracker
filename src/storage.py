"""Storage module: loads and saves the data file (JSON).

This is the only module that touches the file system.
Design reference: docs/design.md section 5.2 (safe save).
"""

import json
import os

from validation import MAX_AMOUNT_CENTS, parse_date

DATA_VERSION = 1
MAX_FILE_BYTES = 10 * 1024 * 1024   # 10 MB: far more than a personal tracker needs (~50,000 records)

# Status values returned by load_data so main.py can tell the user what happened.
STATUS_OK = "ok"
STATUS_MISSING = "missing"
STATUS_CORRUPT = "corrupt"


def new_data():
    """Return a fresh, empty data structure."""
    return {
        "version": DATA_VERSION,
        "next_id": 1,
        "transactions": [],
        "budgets": {},
    }


def _is_valid_structure(data):
    """Check that loaded JSON has the shape the program expects.

    A file can be valid JSON but still wrong (edited by hand, wrong file),
    so the content is checked before the program trusts it.
    """
    if not isinstance(data, dict):
        return False
    if not isinstance(data.get("next_id"), int) or data["next_id"] < 1:
        return False
    if not isinstance(data.get("budgets"), dict):
        return False
    if not isinstance(data.get("transactions"), list):
        return False

    for category, limit in data["budgets"].items():
        if not isinstance(category, str) or not isinstance(limit, int) \
                or isinstance(limit, bool) or not 0 < limit <= MAX_AMOUNT_CENTS:
            return False

    required = {"id": int, "date": str, "type": str,
                "amount_cents": int, "category": str, "description": str}
    seen_ids = set()
    for t in data["transactions"]:
        if not isinstance(t, dict):
            return False
        for key, expected_type in required.items():
            # bool is a subclass of int in Python, so reject it explicitly.
            if not isinstance(t.get(key), expected_type) or isinstance(t.get(key), bool):
                return False
        if t["type"] not in ("income", "expense"):
            return False
        if not 0 < t["amount_cents"] <= MAX_AMOUNT_CENTS:
            return False
        if parse_date(t["date"])[0] is None or t["category"].strip() == "":
            return False
        if t["id"] in seen_ids or t["id"] >= data["next_id"]:
            return False
        seen_ids.add(t["id"])
    return True


def load_data(path):
    """Load data from path.

    Returns (data, status):
      - file missing  -> (empty data, STATUS_MISSING)
      - file unusable -> (empty data, STATUS_CORRUPT); the bad file is renamed
        to <path>.corrupt so the user's records are never silently overwritten
      - file good     -> (loaded data, STATUS_OK)
    """
    if not os.path.exists(path):
        return new_data(), STATUS_MISSING

    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            data = None                      # refuse to read an absurdly large file into memory
        else:
            with open(path, "r", encoding="utf-8-sig") as f:   # utf-8-sig also accepts the BOM that Windows Notepad adds
                data = json.load(f)
    except (OSError, ValueError, RecursionError):
        # ValueError covers bad JSON, bad UTF-8 and over-long numbers;
        # RecursionError covers a file nested thousands of levels deep.
        data = None

    if data is None or not _is_valid_structure(data):
        _keep_corrupt_copy(path)
        return new_data(), STATUS_CORRUPT

    return data, STATUS_OK


def _keep_corrupt_copy(path):
    """Rename an unusable data file so it is preserved, not overwritten."""
    backup = path + ".corrupt"
    try:
        os.replace(path, backup)
    except OSError:
        pass  # If even this fails, the program still starts with empty data.


def _open_private(path):
    """Create a NEW file readable and writable by the owner only (mode 600).

    O_EXCL makes the call fail if anything already exists at that path, and
    O_NOFOLLOW (where the system has it) refuses symbolic links, so a link
    planted at the temporary file's name cannot redirect the write elsewhere.
    """
    flags = (os.O_WRONLY | os.O_CREAT | os.O_EXCL
             | getattr(os, "O_NOFOLLOW", 0)    # not available on Windows
             | getattr(os, "O_BINARY", 0))     # Windows only: stops double newline translation
    return os.fdopen(os.open(path, flags, 0o600), "w", encoding="utf-8")


def save_data(path, data):
    """Save data to path safely. Returns True on success, False on failure.

    The data is written to a temporary file first and then swapped in with
    os.replace(), which is atomic. If the program crashes mid-write, the
    original file is still intact. The file is created with owner-only permissions.
    """
    temp_path = path + ".tmp"
    try:
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)

        if os.path.lexists(temp_path):
            # Stale file from a crash, or a planted link. remove() deletes the link itself, not its target.
            os.remove(temp_path)

        with _open_private(temp_path) as f:
            json.dump(data, f, indent=2)
            f.flush()
            os.fsync(f.fileno())  # make sure bytes reach the disk before the swap

        os.replace(temp_path, path)
        return True
    except (OSError, TypeError, ValueError):
        # Clean up the temp file; the data in memory is unchanged.
        try:
            if os.path.lexists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass
        return False
