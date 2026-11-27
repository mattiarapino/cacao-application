"""Tests for the update of all sources (cocoa_risk/update.py), step 6. Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date, timedelta

import pandas as pd
import requests

from cocoa_risk import catalog, config, db, update


def test_start_date_uses_series_start_when_empty(temp_db):
    s = catalog.SERIES_BY_ID["fx_chf_per_usd"]
    assert update.start_date(s) == date.fromisoformat(s.start)


def test_start_date_goes_back_by_the_overlap(temp_db):
    db.upsert(pd.DataFrame({"date": ["2026-11-20"], "series_id": ["fx_chf_per_usd"],
                            "value": [0.84]}), "series_values")
    s = catalog.SERIES_BY_ID["fx_chf_per_usd"]
    assert update.start_date(s) == date(2026, 11, 20) - timedelta(days=config.UPDATE_OVERLAP_DAYS)


def test_one_failing_source_does_not_stop_the_others(monkeypatch, temp_db):
    """FRED works, Yahoo is offline, Open-Meteo answers with an error, NOAA works."""
    def fred_ok(series, start, end):
        return pd.DataFrame({"date": ["2026-11-20"], "series_id": [series.series_id], "value": [1.0]})

    def offline(*args, **kwargs):
        raise requests.ConnectionError("no internet")

    def broken(*args, **kwargs):
        raise ValueError("unexpected answer")

    monkeypatch.setattr(update.fred, "fetch", fred_ok)
    monkeypatch.setattr(update.yahoo, "fetch_cocoa", offline)
    monkeypatch.setattr(update.yahoo, "fetch_series", offline)
    monkeypatch.setattr(update.open_meteo, "fetch", broken)
    monkeypatch.setattr(update.cftc, "fetch", broken)
    monkeypatch.setattr(update.gscpi, "fetch", broken)
    monkeypatch.setattr(update.noaa, "fetch", lambda: pd.DataFrame(
        {"month": ["2026-09-01"], "season": ["ASO"], "roni": [1.97]}))

    seen = []
    results = update.update_all(progress=lambda i, n, r: seen.append(i))
    by_id = {r.source: r for r in results}

    assert by_id["fx_chf_per_usd"].status == "ok" and by_id["fx_chf_per_usd"].rows_added == 1
    assert by_id["cocoa_close"].status == "offline"
    assert by_id["weather"].status == "error"
    assert by_id["roni"].status == "ok"
    assert len(seen) == len(results)  # progress after every source
    # Every source in the catalog now has a loader.
    assert len(results) == len(catalog.SERIES)
    # Every result is in the update log.
    assert len(db.read("SELECT * FROM update_log")) == len(results)


def test_cocoa_update_recomputes_roll_flags(monkeypatch, temp_db):
    idx = pd.bdate_range("2026-01-02", "2026-12-31")
    close = [5000.0] * len(idx)
    df = pd.DataFrame({"date": idx.strftime("%Y-%m-%d"), "open": close, "high": close,
                       "low": close, "close": close, "volume": 0, "is_roll_jump": 0})
    monkeypatch.setattr(update.yahoo, "fetch_cocoa", lambda start, end: df)
    assert update._update_cocoa(catalog.SERIES_BY_ID["cocoa_close"]) == len(idx)
    assert db.read("SELECT SUM(is_roll_jump) n FROM prices")["n"].iloc[0] == 0


def test_offline_detection_for_yfinance_style_errors():
    assert update._is_offline(Exception("Could not resolve host: query2.finance.yahoo.com"))
    assert not update._is_offline(ValueError("Yahoo returned no data for CC=F"))
