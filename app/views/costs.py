"""Cost comparison page: cost per claim / per beneficiary and share of GLP-1 spending by drug.

Calls GET /costs on the API. Run on its own with `streamlit run app/views/costs.py`, or call
render() from the main app's tab.
"""

import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.environ.get("API_URL", "http://localhost:8000")
YEARS = list(range(2024, 2018, -1))  # years in the data, newest first
STATES = ["AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS",
          "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC",
          "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY"]
NATIONAL = "All states (national)"


def fetch_costs(year, state):
    """Call the API. Returns (rows, error message)."""
    params = {"year": year}
    if state != NATIONAL:
        params["state"] = state
    try:
        response = requests.get(f"{API_URL}/costs", params=params, timeout=10)
    except requests.RequestException:
        return None, f"Can't reach the API at {API_URL}. Start it with: uvicorn api.main:app --reload"
    if response.status_code != 200:
        return None, response.json().get("detail", f"API error {response.status_code}")
    return response.json(), None


def render():
    st.header("Cost comparison")
    st.write("What each GLP-1 drug costs Medicare Part D per prescription and per patient, "
             "and each drug's share of total GLP-1 spending.")

    left, right = st.columns(2)
    year = left.selectbox("Year", YEARS)
    state = right.selectbox("State", [NATIONAL, *STATES])

    rows, error = fetch_costs(year, state)
    if error:
        st.error(error)
        return
    df = pd.DataFrame(rows).set_index("drug")

    measure = st.radio("Cost measure", ["Cost per claim", "Cost per beneficiary"], horizontal=True)
    column = "cost_per_claim" if measure == "Cost per claim" else "cost_per_bene"
    st.subheader(f"{measure} ($), {year}, {state}")
    st.bar_chart(df[column].dropna().sort_values(ascending=False))

    st.subheader("Share of GLP-1 spending (%)")
    st.bar_chart(df["share_pct"])

    table = df.rename(columns={"cost_per_claim": "Cost per claim ($)", "cost_per_bene": "Cost per beneficiary ($)",
                               "share_pct": "Share of spending (%)"})
    st.dataframe(table, width="stretch")
    if df["cost_per_bene"].isna().any():
        st.caption("Blank cost per beneficiary: CMS hides beneficiary counts under 11 for privacy.")
    st.caption("Source: CMS Medicare Part D Prescribers by Geography and Drug. Medicare mostly covers people "
               "65+, and generally excludes weight-loss-only drugs, so Wegovy and Zepbound look small.")


if __name__ == "__main__":
    render()
