# In-Memory Account Ledger Core

Python 3.12, no database, persistence, web layer or UI.

## Run (Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
pytest -v
python -m ledger.cli
```

If activation is restricted, run `.venv\Scripts\python.exe -m pip install -e ".[dev]"` and `.venv\Scripts\python.exe -m ledger.cli`.

The CLI prints per-day ledger closing balance, available balance, fees, daily interest, authorization state and replay errors. Final Day 6 interest capitalization is printed separately.

## Design

- Immutable append-only ledger entries; reversals are compensating entries.
- `Decimal` monetary arithmetic; AED 2 decimals and BHD 3 decimals.
- Authorization holds affect available balance, not ledger balance.
- Event list order is arrival order; value dates determine accounting inclusion.
- Daily interest is rounded before summation and capitalized once at Day 6.
- See `AMBIGUITIES.md` for explicit policy decisions and `REJECTED.md` for refused criteria.

One intentionally failing design-expectation test is marked `xfail(strict=True)`. Pytest reports XFAIL while the rest of the suite passes. Remove the marker to see the underlying failure.
