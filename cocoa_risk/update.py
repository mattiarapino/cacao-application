"""Update of all data sources: load only missing days and report a status per source (R2-S5).

Called by the update button in the app and by scripts/build_database.py. Each source
runs on its own: if one API fails or there is no internet, the others still run and
the data already in the database stays untouched. The app then simply works with
the last stored state.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

import pandas as pd
import requests

from cocoa_risk import catalog, config, db
from cocoa_risk.catalog import Series
from cocoa_risk.sources import cftc, fred, gscpi, noaa, open_meteo, yahoo


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
@dataclass
class UpdateResult:
    """Result of one source in one update run, shown on the Data page."""

    source: str        # series ID from the catalog
    name: str          # display name
    status: str        # "ok", "error" or "offline"
    rows_added: int
    message: str


# ---------- When does a source need to start? ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def start_date(series: Series) -> date:
    """First day to load: last stored day minus a small overlap, or the series start.

    The overlap reloads the last days, because sources correct recent values later.
    """
    if series.table == "series_values":
        last = db.max_date("series_values", series.series_id)
    else:
        last = db.max_date(series.table)
    if last is None:
        return date.fromisoformat(series.start)
    return date.fromisoformat(last) - timedelta(days=config.UPDATE_OVERLAP_DAYS)


# ---------- One function per kind of source; each returns the number of new rows ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_cocoa(series: Series) -> int:
    """Cocoa futures CC=F (yfinance) into "prices", then flag the contract rolls again."""
    new = db.upsert(yahoo.fetch_cocoa(start_date(series), date.today()), "prices")
    # Roll jumps need the whole history (rolling window), so they are recomputed here.
    prices = db.read("SELECT * FROM prices ORDER BY date")
    close = pd.Series(prices["close"].to_numpy(), index=pd.to_datetime(prices["date"]))
    prices["is_roll_jump"] = yahoo.flag_roll_jumps(close).to_numpy()
    db.upsert(prices, "prices")
    return new


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_yahoo_series(series: Series) -> int:
    """Other Yahoo series (e.g. Lindt and Barry Callebaut shares) into "series_values"."""
    return db.upsert(yahoo.fetch_series(series, start_date(series), date.today()), "series_values")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_fred(series: Series) -> int:
    """One FRED series (FX rates, oil, IMF commodity prices) into "series_values"."""
    return db.upsert(fred.fetch(series, start_date(series), date.today()), "series_values")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_cftc(series: Series) -> int:
    """Weekly CFTC fund positions in cocoa into "series_values"."""
    return db.upsert(cftc.fetch(series, start_date(series), date.today()), "series_values")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_gscpi(series: Series) -> int:
    """Monthly NY Fed supply chain index into "series_values"."""
    return db.upsert(gscpi.fetch(series, start_date(series), date.today()), "series_values")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_weather(series: Series) -> int:
    """Daily rain and temperature of all weather points (Open-Meteo) into "weather_daily"."""
    return db.upsert(open_meteo.fetch(start_date(series), date.today()), "weather_daily")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _update_roni(series: Series) -> int:
    """El Niño index RONI (NOAA) into "enso"."""
    # The file is small and NOAA revises older values, so it is always replaced in full.
    return db.replace_all(noaa.fetch(), "enso")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _job_for(series: Series) -> Callable[[Series], int] | None:
    """Pick the update function for a catalog entry (None = no loader for it)."""
    # The cocoa price has its own job (roll flags); all others are chosen by provider.
    if series.series_id == "cocoa_close":
        return _update_cocoa
    return {
        "yahoo": _update_yahoo_series,
        "fred": _update_fred,
        "open_meteo": _update_weather,
        "noaa": _update_roni,
        "cftc": _update_cftc,
        "gscpi": _update_gscpi,
    }.get(series.provider)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def _is_offline(exc: Exception) -> bool:
    """True if the error means "no connection" rather than "the API answered badly"."""
    if isinstance(exc, (requests.ConnectionError, requests.Timeout)):
        return True
    text = f"{type(exc).__name__} {exc}".lower()
    # yfinance uses its own HTTP library, so its connection errors look different.
    return any(word in text for word in ("resolve host", "connection", "timed out", "network"))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_update.py + test_app.py
def update_all(progress: Callable[[int, int, UpdateResult], None] | None = None) -> list[UpdateResult]:
    """Update every source that has a loader, one after the other.

    Args:
        progress: Optional function called after each source with
            (number done, total, result), e.g. to move a progress bar in the app.

    Returns:
        One UpdateResult per source, in catalog order.
    """
    # Make sure the tables exist, then collect one job per catalog series.
    db.init_db()
    jobs = [(s, _job_for(s)) for s in catalog.SERIES if _job_for(s) is not None]
    results = []
    # Run every job on its own: an error is logged and the next source continues.
    for i, (series, job) in enumerate(jobs, start=1):
        try:
            rows = job(series)
            result = UpdateResult(series.series_id, series.name, "ok", rows,
                                  f"{rows} new rows" if rows else "already up to date")
        except Exception as exc:  # noqa: BLE001 - one failing source must not stop the others
            status = "offline" if _is_offline(exc) else "error"
            result = UpdateResult(series.series_id, series.name, status, 0,
                                  f"{type(exc).__name__}: {str(exc)[:200]}")
        # Log the result and report progress to the page.
        db.log_update(result.source, result.status, result.rows_added, result.message)
        results.append(result)
        if progress is not None:
            progress(i, len(jobs), result)
    return results
