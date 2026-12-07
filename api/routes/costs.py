"""GET /costs: cost per claim, cost per beneficiary and share of GLP-1 spending for each drug."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from api.db import TABLE, get_db
from api.validation import validate_state, validate_year

router = APIRouter()


@router.get("/costs")
def get_costs(year: int, state: str | None = None, db: sqlite3.Connection = Depends(get_db)):
    """One row per drug for the year, in the state or nationally if no state is given.

    cost_per_bene is None where CMS suppressed the beneficiary count (fewer than 11 people).
    Rows are sorted by share of spending, largest first; shares add up to 100.
    """
    year = validate_year(year)
    state = validate_state(state) if state else "US"

    rows = db.execute(
        f"SELECT drug, claims, spending, beneficiaries FROM {TABLE} WHERE year = ? AND state = ?",
        (year, state),
    ).fetchall()
    rows = [r for r in rows if r["spending"] is not None and r["spending"] > 0]
    if not rows:
        where = "nationally" if state == "US" else f"in {state}"
        raise HTTPException(status_code=404, detail=f"No GLP-1 data for {year} {where}")

    total = sum(r["spending"] for r in rows)
    result = [
        {
            "drug": r["drug"],
            "cost_per_claim": round(r["spending"] / r["claims"], 2) if r["claims"] else None,
            "cost_per_bene": round(r["spending"] / r["beneficiaries"], 2) if r["beneficiaries"] else None,
            "share_pct": round(100 * r["spending"] / total, 2),
        }
        for r in rows
    ]
    return sorted(result, key=lambda row: row["share_pct"], reverse=True)
