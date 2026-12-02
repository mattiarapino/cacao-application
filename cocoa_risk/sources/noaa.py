"""Loader for the El Niño index RONI from NOAA's Climate Prediction Center (R2-S6).

RONI (Relative Oceanic Niño Index) measures how much warmer or colder the tropical
Pacific is than normal. El Niño years (RONI >= +0.5) tend to bring dry weather to
West Africa and lower cocoa harvests. Public text file, no API key:
https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import io

import pandas as pd

from cocoa_risk.sources import http

RONI_URL = "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt"

# Each value covers 3 months (e.g. DJF = Dec-Jan-Feb). It is stored under its
# middle month. NOAA gives DJF the year of January, NDJ the year of November.
SEASON_CENTRE_MONTH = {
    "DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
    "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12,
}
# Thresholds used by NOAA for the phases.
EL_NINO, LA_NINA = 0.5, -0.5


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_noaa.py
def parse(text: str) -> pd.DataFrame:
    """Turn the RONI text file into rows for the table enso.

    The file has the columns SEAS, YR, ANOM, separated by spaces (checked 24.11.2026).
    The last column is taken as the value, so an extra column would not break it.

    Returns:
        DataFrame with month (YYYY-MM-01), season, roni.
    """
    # Whitespace-separated file: season, year, ..., RONI value in the last column.
    raw = pd.read_csv(io.StringIO(text), sep=r"\s+")
    season = raw.iloc[:, 0].astype(str).str.upper()
    year = pd.to_numeric(raw.iloc[:, 1], errors="coerce")
    value = pd.to_numeric(raw.iloc[:, -1], errors="coerce")
    # Each 3-month season is stored on its centre month (e.g. DJF -> January).
    month = season.map(SEASON_CENTRE_MONTH)
    df = pd.DataFrame({"year": year, "month_no": month, "season": season, "roni": value}).dropna()
    df = df[df["roni"].abs() < 10]  # -99.9 and similar mark missing values
    df["month"] = [f"{int(y):04d}-{int(m):02d}-01" for y, m in zip(df["year"], df["month_no"])]
    return df[["month", "season", "roni"]].drop_duplicates("month", keep="last").reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_noaa.py
def fetch() -> pd.DataFrame:
    """Download the complete RONI file (it is small, so it is always loaded in full)."""
    return parse(http.get(RONI_URL).text)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_noaa.py
def phase(roni: float) -> str:
    """Name of the ENSO phase for a RONI value: 'El Niño', 'La Niña' or 'Neutral'."""
    if roni >= EL_NINO:
        return "El Niño"
    if roni <= LA_NINA:
        return "La Niña"
    return "Neutral"
