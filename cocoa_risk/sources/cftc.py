"""Loader for the CFTC Commitments of Traders report, cocoa contract (R2-S8).

Every week the US Commodity Futures Trading Commission publishes how many cocoa
futures large speculators ("non-commercial" traders such as funds) hold long and
short. Their net position shows how strongly they bet on rising prices. Data as of
Tuesday, published on Friday (3 days later). Public Socrata API, no key:
https://publicreporting.cftc.gov/resource/6dca-aqww (Legacy report, futures only)

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from cocoa_risk.catalog import Series
from cocoa_risk.sources import http

API_URL = "https://publicreporting.cftc.gov/resource/6dca-aqww.json"
DATE_FIELD = "report_date_as_yyyy_mm_dd"
LONG_FIELD = "noncomm_positions_long_all"
SHORT_FIELD = "noncomm_positions_short_all"


def parse(rows: list[dict], series_id: str) -> pd.DataFrame:
    """Turn the API rows into net positions (long minus short) for series_values.

    Args:
        rows: JSON rows of the Socrata API.
        series_id: Our series ID from the catalog.

    Returns:
        DataFrame with date, series_id, value (net contracts; negative = net short).
    """
    if not rows:
        return pd.DataFrame(columns=["date", "series_id", "value"])
    raw = pd.DataFrame(rows)
    missing = [f for f in (DATE_FIELD, LONG_FIELD, SHORT_FIELD) if f not in raw.columns]
    if missing:
        raise ValueError(f"CFTC answer is missing the fields {missing}")
    df = pd.DataFrame({
        "date": pd.to_datetime(raw[DATE_FIELD], errors="coerce").dt.strftime("%Y-%m-%d"),
        "series_id": series_id,
        "value": pd.to_numeric(raw[LONG_FIELD], errors="coerce")
                 - pd.to_numeric(raw[SHORT_FIELD], errors="coerce"),
    }).dropna()
    return df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True)


def fetch(series: Series, start: date, end: date) -> pd.DataFrame:
    """Download the weekly cocoa net position of funds for [start, end].

    Args:
        series: Catalog entry with provider "cftc"; remote_id is the CFTC contract code.
    """
    rows = http.get(API_URL, params={
        "cftc_contract_market_code": series.remote_id,
        "$where": f"{DATE_FIELD} between '{start.isoformat()}T00:00:00' "
                  f"and '{end.isoformat()}T23:59:59'",
        "$select": f"{DATE_FIELD},{LONG_FIELD},{SHORT_FIELD}",
        "$order": DATE_FIELD,
        "$limit": "50000",
    }).json()
    return parse(rows, series.series_id)
