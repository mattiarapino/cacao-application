"""Loader for the Open-Meteo Historical Weather API (R2-S2).

Daily rain, mean temperature and soil moisture (0-7 cm) at the 6 cocoa locations
in Côte d'Ivoire and Ghana (decision D5). The values are ERA5 reanalysis, not
weather stations. Free for non-commercial use, no API key:
https://open-meteo.com/en/docs/historical-weather-api

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from cocoa_risk import config
from cocoa_risk.sources import http

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
# API variable name -> column in the table weather_daily
VARIABLES = {
    "precipitation_sum": "precip_mm",
    "temperature_2m_mean": "temp_mean_c",
    "soil_moisture_0_to_7cm_mean": "soil_moisture",
}
# Long periods are loaded in blocks of 10 years, so no single request gets too big.
BLOCK_YEARS = 10


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_open_meteo.py
def _blocks(start: date, end: date) -> list[tuple[date, date]]:
    """Split [start, end] into periods of at most BLOCK_YEARS years."""
    blocks = []
    current = start
    while current <= end:
        block_end = min(date(current.year + BLOCK_YEARS - 1, 12, 31), end)
        blocks.append((current, block_end))
        current = date(block_end.year + 1, 1, 1)
    return blocks


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_open_meteo.py
def parse(answer: list | dict, point_ids: list[str]) -> pd.DataFrame:
    """Turn the Open-Meteo JSON answer into rows for the table weather_daily.

    With several locations the API returns a list with one entry per location, in
    the same order as the coordinates in the request.

    Args:
        answer: Parsed JSON (list for several locations, dict for one).
        point_ids: Our IDs of the requested locations, in request order.

    Returns:
        DataFrame with date, point_id, precip_mm, temp_mean_c, soil_moisture.
        Days without any value (the newest days are not ready yet) are dropped.
    """
    # One request returns one answer per location, in the order of point_ids.
    answers = answer if isinstance(answer, list) else [answer]
    if len(answers) != len(point_ids):
        raise ValueError(f"Expected {len(point_ids)} locations, got {len(answers)}")
    frames = []
    # One table per location with the daily variables, then all stacked.
    for point_id, loc in zip(point_ids, answers):
        daily = loc["daily"]
        frame = pd.DataFrame({"date": daily["time"], "point_id": point_id})
        for api_name, column in VARIABLES.items():
            frame[column] = pd.to_numeric(pd.Series(daily.get(api_name, [None] * len(frame))),
                                          errors="coerce")
        frames.append(frame)
    # Drop days without any value.
    df = pd.concat(frames, ignore_index=True)
    df = df.dropna(subset=list(VARIABLES.values()), how="all")
    df.loc[df["precip_mm"] < 0, "precip_mm"] = None  # physically impossible values
    return df.reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_open_meteo.py
def fetch(start: date, end: date) -> pd.DataFrame:
    """Download the weather of all 6 locations for [start, end].

    All locations go into one request per 10-year block (comma-separated coordinates).

    Returns:
        DataFrame in the layout of the table weather_daily.
    """
    # Never ask for days in the future.
    points = config.WEATHER_POINTS
    end = min(end, date.today())
    frames = []
    # Download in blocks of years, all six locations in one request each.
    for block_start, block_end in _blocks(start, end):
        response = http.get(ARCHIVE_URL, params={
            "latitude": ",".join(str(p["lat"]) for p in points),
            "longitude": ",".join(str(p["lon"]) for p in points),
            "start_date": block_start.isoformat(),
            "end_date": block_end.isoformat(),
            "daily": ",".join(VARIABLES),
            "timezone": "GMT",
        })
        frames.append(parse(response.json(), [p["point_id"] for p in points]))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
