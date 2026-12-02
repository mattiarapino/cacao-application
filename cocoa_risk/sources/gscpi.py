"""Loader for the Global Supply Chain Pressure Index (GSCPI) of the New York Fed (R2-S8).

The GSCPI combines shipping costs (e.g. container freight rates) and delivery times
into one number: 0 = normal, +1 = one standard deviation more pressure than usual.
It stands for logistics costs in the app. Monthly Excel download, no key:
https://www.newyorkfed.org/research/policy/gscpi

The file is an old Excel format (.xls) even though it is named .xlsx (found in the
smoke test, step 0); pandas reads it with the python-calamine package.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import io
from datetime import date

import pandas as pd

from cocoa_risk.catalog import Series
from cocoa_risk.sources import http

DOWNLOAD_URL = ("https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/"
                "downloads/gscpi_data.xlsx")
SHEET_HINT = "monthly"  # the sheet "GSCPI Monthly Data"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_gscpi.py
def parse(content: bytes, series_id: str) -> pd.DataFrame:
    """Read the monthly sheet of the Excel file into rows for series_values.

    The sheet has a date column and a value column, possibly with title rows above.
    Every row where both can be read as date and number is kept.

    Returns:
        DataFrame with date (first day of the month), series_id, value.
    """
    # Read all sheets and take the one with the index values (fallback: the first).
    sheets = pd.read_excel(io.BytesIO(content), sheet_name=None, header=None, engine="calamine")
    name = next((n for n in sheets if SHEET_HINT in n.lower()), next(iter(sheets)))
    raw = sheets[name]
    # First column month, second column index value.
    df = pd.DataFrame({
        "date": pd.to_datetime(raw.iloc[:, 0], errors="coerce", format="mixed"),
        "value": pd.to_numeric(raw.iloc[:, 1], errors="coerce"),
    }).dropna()
    if df.empty:
        raise ValueError(f"No GSCPI values found in sheet '{name}'")
    # Store every value on the first day of its month.
    df["date"] = df["date"].dt.to_period("M").dt.start_time.dt.strftime("%Y-%m-%d")
    df.insert(1, "series_id", series_id)
    return df.drop_duplicates("date", keep="last").reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_gscpi.py
def fetch(series: Series, start: date, end: date) -> pd.DataFrame:
    """Download the file (small, always complete) and keep the months in [start, end]."""
    df = parse(http.get(DOWNLOAD_URL).content, series.series_id)
    return df[(df["date"] >= start.replace(day=1).isoformat())
              & (df["date"] <= end.isoformat())].reset_index(drop=True)
