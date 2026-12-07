"""Shared SQLite connection.

Uses data/medicare.db (built by the data pipeline) when it exists. Until then it builds
data/sample.db from data/sample.csv so every endpoint can run against real CMS rows.
Both files use one table, `prescriptions`: year, state, drug, generic, claims, spending, beneficiaries.
State "US" holds the national totals.
"""

import os
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
TABLE = "prescriptions"


def database_path():
    """MEDICARE_DB if set, else medicare.db, else a database built from sample.csv."""
    if os.environ.get("MEDICARE_DB"):
        return Path(os.environ["MEDICARE_DB"])
    full = DATA_DIR / "medicare.db"
    if full.exists():
        return full
    sample = DATA_DIR / "sample.db"
    if not sample.exists():
        build_from_csv(DATA_DIR / "sample.csv", sample)
    return sample


def build_from_csv(csv_path, db_path):
    """Load a cleaned CSV into the prescriptions table."""
    df = pd.read_csv(csv_path)
    with sqlite3.connect(db_path) as conn:
        df.to_sql(TABLE, conn, if_exists="replace", index=False)


def get_db():
    """FastAPI dependency: one connection per request, rows readable by column name."""
    conn = sqlite3.connect(database_path(), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()
