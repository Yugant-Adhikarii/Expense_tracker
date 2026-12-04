# Testing Documentation
*(to complete in Phase 3)*

| ID | Requirement | Input | Expected | Actual | Pass/Fail | Evidence |
|---|---|---|---|---|---|---|

## Defects and fixes
| # | Description | Cause | Fix | Retested |
|---|---|---|---|---|
| 1 | `parse_amount` accepted Arabic-Indic digits (`١٢` became 12.00) | Regex `\d` matches Unicode digits, not only 0-9 | Replaced `\d` with `[0-9]` in amount and date patterns (`validation.py`) | Yes, `tests/check_storage_validation.py` passes |
