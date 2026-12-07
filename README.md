# GLP-1 Medicare Explorer

An interactive app for exploring Medicare Part D spending on and use of GLP-1 drugs (Ozempic, Wegovy,
Mounjaro, Trulicity and related drugs) by year, state and drug.

Streamlit sends HTTP requests to a FastAPI backend; FastAPI validates the inputs, queries SQLite and
returns JSON; Streamlit draws the tables and charts.

## Setup

```
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

## Run

In one terminal, start the API:

```
uvicorn api.main:app --reload
```

In a second terminal, start the app page:

```
streamlit run app/views/costs.py
```

The page calls the API at `http://localhost:8000`. If the API runs elsewhere, set `API_URL`
(for example `API_URL=http://localhost:8765`).

## Test

```
python -m pytest
```

## Data

Source: CMS **Medicare Part D Prescribers by Geography and Drug**, filtered to GLP-1 drugs
(semaglutide, tirzepatide, dulaglutide, liraglutide, exenatide, lixisenatide), data years 2019-2024.

- `data/sample.csv`: GLP-1 rows for the 50 states, DC and the national total ("US"), one row per
  year, state and brand. Pack sizes are merged (Victoza 2-Pak and 3-Pak -> Victoza; Bydureon Pen ->
  Bydureon). Columns: `year, state, drug, generic, claims` (Tot_Clms), `spending` (Tot_Drug_Cst, in
  dollars), `beneficiaries` (Tot_Benes; blank where CMS suppressed counts under 11).
- `api/db.py` uses `data/medicare.db` when the full pipeline has built it; otherwise it builds
  `data/sample.db` from `sample.csv` on first use. Both use one table, `prescriptions`.

## Features

### Cost comparison (Shloka Nathan)

Branch: `feature/cost-compare`. Files: `api/validation.py`, `api/routes/costs.py`,
`app/views/costs.py`, `tests/test_costs.py`.

For a chosen year and state (or the whole country), shows each GLP-1 drug's **cost per claim**
(spending / claims), **cost per beneficiary** (spending / beneficiaries) and **share of GLP-1
spending** (the drug's spending / all GLP-1 spending, adding up to 100%).

`GET /costs?year=2024&state=MA` returns, largest share first:

```
[{"drug": "Ozempic", "cost_per_claim": 1216.35, "cost_per_bene": 6579.03, "share_pct": 37.57}, ...]
```

- `state` is optional (national totals without it) and any case ("ma" works).
- Invalid inputs (unknown state, year outside 2013-2024, non-numeric or missing year) return **400**
  with a message; a valid query with no data returns **404**.
- `cost_per_bene` is `null` where CMS suppressed the beneficiary count.

Shared piece: `api/validation.py`, the checks for drug, year, state and metric that every
endpoint uses.

Tests (`tests/test_costs.py`): shares sum to 100% (on test data and on every year of the real
sample), invalid state returns 400, the cost formulas, the state filter and suppressed counts, bad
or missing year returns 400, and no data returns 404.

## Limitations

- Medicare Part D covers mostly people 65 and older, not all GLP-1 users.
- Medicare generally excludes drugs used only for weight loss, so Wegovy and Zepbound look much
  smaller than Ozempic and Mounjaro.
- CMS releases data yearly with a lag of a year or two.
- CMS hides counts under 11 for privacy, so some cost-per-beneficiary values are blank.
- Merging pack sizes adds their beneficiary counts, so someone who filled both Victoza packs is counted twice.
