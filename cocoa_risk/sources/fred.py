"""Loader for FRED (Federal Reserve Bank of St. Louis), R2-S3, R2-S6, R2-S8.

Downloads the public CSV export of a FRED series, no API key needed (decision D2):
https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES_ID>
Used for the IMF cocoa price (cross-check of CC=F), USD/CHF, EUR, GBP, Brent,
sugar, coffee and palm oil. Which series are loaded is defined in cocoa_risk/catalog.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import io
from datetime import date

import pandas as pd

from cocoa_risk.catalog import Series
from cocoa_risk.sources import http

CSV_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_fred.py
def parse_csv(text: str, series_id: str) -> pd.DataFrame:
    """Turn the FRED CSV text into rows for the table series_values.

    FRED marks missing days (e.g. holidays) with "." instead of a number; these
    rows are dropped.

    Args:
        text: CSV content with the columns observation_date and the series ID.
        series_id: Our own series ID from the catalog, stored with every row.

    Returns:
        DataFrame with the columns date (YYYY-MM-DD), series_id, value.
    """
    # FRED CSV: first column date, second column value.
    raw = pd.read_csv(io.StringIO(text))
    if raw.shape[1] < 2:
        raise ValueError(f"Unexpected FRED answer for {series_id}: {list(raw.columns)}")
    # Turn both columns into proper types; rows that do not parse (e.g. ".") are dropped.
    df = pd.DataFrame({
        "date": pd.to_datetime(raw.iloc[:, 0], errors="coerce"),
        "value": pd.to_numeric(raw.iloc[:, 1], errors="coerce"),
    }).dropna()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df.insert(1, "series_id", series_id)
    return df.reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_fred.py
def fetch(series: Series, start: date, end: date) -> pd.DataFrame:
    """Download one FRED series for the period [start, end].

    Args:
        series: Catalog entry with provider "fred"; remote_id is the FRED series ID.
        start: First day to load.
        end: Last day to load.

    Returns:
        DataFrame with the columns date, series_id, value (only days within the period).
    """
    response = http.get(CSV_URL, params={"id": series.remote_id,
                                         "cosd": start.isoformat(), "coed": end.isoformat()})
    df = parse_csv(response.text, series.series_id)
    # Filter again locally, in case FRED ignores the period parameters.
    return df[(df["date"] >= start.isoformat()) & (df["date"] <= end.isoformat())].reset_index(drop=True)
