"""Tests for GET /costs and the shared validation."""

import sqlite3

import pytest
from fastapi.testclient import TestClient

from api.db import DATA_DIR, TABLE, build_from_csv, get_db
from api.main import app

# Small made-up table: easy numbers to check by hand.
ROWS = [
    # year, state, drug, generic, claims, spending, beneficiaries
    (2023, "US", "Ozempic", "Semaglutide", 100, 3000.0, 20),
    (2023, "US", "Trulicity", "Dulaglutide", 50, 1000.0, 10),
    (2023, "MA", "Ozempic", "Semaglutide", 10, 300.0, 4),
    (2023, "MA", "Byetta", "Exenatide", 4, 100.0, None),  # beneficiaries suppressed by CMS
]


def use_database(path):
    def connect():
        conn = sqlite3.connect(path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    app.dependency_overrides[get_db] = connect
    return TestClient(app)


@pytest.fixture
def client(tmp_path):
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as conn:
        conn.execute(f"CREATE TABLE {TABLE} (year INT, state TEXT, drug TEXT, generic TEXT, claims REAL, "
                     "spending REAL, beneficiaries REAL)")
        conn.executemany(f"INSERT INTO {TABLE} VALUES (?, ?, ?, ?, ?, ?, ?)", ROWS)
    yield use_database(path)
    app.dependency_overrides.clear()


def test_shares_sum_to_100(client):
    response = client.get("/costs", params={"year": 2023})
    assert response.status_code == 200
    assert sum(row["share_pct"] for row in response.json()) == pytest.approx(100, abs=0.05)


def test_invalid_state_returns_400(client):
    response = client.get("/costs", params={"year": 2023, "state": "ZZ"})
    assert response.status_code == 400
    assert "Invalid state" in response.json()["detail"]


def test_costs_are_spending_divided_by_claims_and_beneficiaries(client):
    rows = client.get("/costs", params={"year": 2023}).json()
    assert rows == [  # national by default, biggest share first
        {"drug": "Ozempic", "cost_per_claim": 30.0, "cost_per_bene": 150.0, "share_pct": 75.0},
        {"drug": "Trulicity", "cost_per_claim": 20.0, "cost_per_bene": 100.0, "share_pct": 25.0},
    ]


def test_state_filter_and_suppressed_beneficiaries(client):
    rows = {r["drug"]: r for r in client.get("/costs", params={"year": 2023, "state": "ma"}).json()}
    assert set(rows) == {"Ozempic", "Byetta"}  # lowercase state accepted
    assert rows["Byetta"]["cost_per_bene"] is None  # can't divide by a hidden count
    assert rows["Byetta"]["cost_per_claim"] == 25.0


@pytest.mark.parametrize("params", [{"year": 1999}, {"year": "abc"}, {}])
def test_bad_or_missing_year_returns_400(client, params):
    assert client.get("/costs", params=params).status_code == 400


def test_valid_query_with_no_data_returns_404(client):
    response = client.get("/costs", params={"year": 2015})
    assert response.status_code == 404


def test_real_sample_shares_sum_to_100_everywhere(tmp_path):
    """On the real CMS sample: every state and year adds up to 100%."""
    path = tmp_path / "sample.db"
    build_from_csv(DATA_DIR / "sample.csv", path)
    client = use_database(path)
    try:
        for year in range(2019, 2025):
            for state in [None, "MA", "CA", "TX", "WY"]:
                params = {"year": year, **({"state": state} if state else {})}
                rows = client.get("/costs", params=params).json()
                assert sum(r["share_pct"] for r in rows) == pytest.approx(100, abs=0.1), params
    finally:
        app.dependency_overrides.clear()
