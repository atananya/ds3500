"""Shared input checks for every endpoint. Each check returns the cleaned value or raises HTTP 400."""

from fastapi import HTTPException

# Brand names exactly as they appear in the CMS data (pack sizes merged, e.g. Victoza 2-Pak/3-Pak -> Victoza).
VALID_DRUGS = {"Adlyxin", "Bydureon", "Bydureon Bcise", "Byetta", "Liraglutide", "Mounjaro", "Ozempic",
               "Rybelsus", "Saxenda", "Trulicity", "Victoza", "Wegovy", "Zepbound"}
VALID_YEARS = range(2013, 2025)  # years CMS has published
VALID_STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ "
                   "NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
VALID_METRICS = {"claims", "spending", "beneficiaries",
                 "claims_per_bene", "cost_per_claim", "cost_per_bene"}


def _check(value, allowed, name):
    if value not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid {name}: {value}")
    return value


def validate_drug(drug):
    return _check(drug, VALID_DRUGS, "drug")


def validate_year(year):
    return _check(year, VALID_YEARS, "year")


def validate_state(state):
    """Two-letter code, any case: "ma" and " MA " both become "MA"."""
    cleaned = state.strip().upper() if isinstance(state, str) else state
    return _check(cleaned, VALID_STATES, "state")


def validate_metric(metric):
    return _check(metric, VALID_METRICS, "metric")
