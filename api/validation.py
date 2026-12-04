from fastapi import HTTPException

# Placeholders: swap for values from medicare.db once the pipeline is merged.
# Drug names must match the data's spelling exactly.
VALID_DRUGS = {"Ozempic", "Wegovy", "Mounjaro", "Trulicity", "Victoza",
               "Rybelsus", "Zepbound", "Saxenda", "Byetta", "Bydureon Bcise"}
VALID_YEARS = range(2013, 2025)
VALID_STATES = set("AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split())
VALID_METRICS = {"claims", "spending", "beneficiaries",
                 "claims_per_bene", "cost_per_claim", "cost_per_bene"}

def _check(value, allowed, name):
    if value not in allowed:
        raise HTTPException(status_code=400, detail=f"Invalid {name}: {value}")
    return value

def validate_drug(drug): return _check(drug, VALID_DRUGS, "drug")
def validate_year(year): return _check(year, VALID_YEARS, "year")
def validate_state(state): return _check(state, VALID_STATES, "state")
def validate_metric(metric): return _check(metric, VALID_METRICS, "metric")
