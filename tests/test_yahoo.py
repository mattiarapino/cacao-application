"""Tests for the Yahoo loader (cocoa_risk/sources/yahoo.py), step 3. Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import numpy as np
import pandas as pd

from cocoa_risk import catalog, db
from cocoa_risk.sources import yahoo


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def fake_history(closes, start="2026-11-16", tz="America/New_York"):
    """Build a DataFrame shaped like yfinance's Ticker.history (time-zone aware index)."""
    idx = pd.date_range(start, periods=len(closes), freq="B", tz=tz)
    return pd.DataFrame({"Open": closes, "High": closes, "Low": closes, "Close": closes,
                         "Volume": [100.0] * len(closes)}, index=idx)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
class FakeTicker:
    """Stands in for yf.Ticker and returns a prepared table."""

    def __init__(self, table):
        """Keep the table the fake ticker returns."""
        self.table = table

    def history(self, **kwargs):
        """Return the prepared price table like yfinance.Ticker.history."""
        return self.table


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fetch_cocoa_cleans_dates_and_drops_implausible_prices(monkeypatch):
    """Fetch cocoa cleans dates and drops implausible prices."""
    table = fake_history([5400.0, 5450.0, 50.0, 5500.0])  # 50 USD/t is not plausible
    monkeypatch.setattr(yahoo.yf, "Ticker", lambda t: FakeTicker(table))
    df = yahoo.fetch_cocoa(date(2026, 11, 16), date(2026, 11, 19))
    assert list(df.columns) == ["date", "open", "high", "low", "close", "volume", "is_roll_jump"]
    assert df["date"].tolist() == ["2026-11-16", "2026-11-17", "2026-11-19"]
    assert df["close"].tolist() == [5400.0, 5450.0, 5500.0]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_cocoa_rows_fit_into_the_database(monkeypatch, temp_db):
    """Cocoa rows fit into the database."""
    monkeypatch.setattr(yahoo.yf, "Ticker", lambda t: FakeTicker(fake_history([5400.0, 5450.0])))
    df = yahoo.fetch_cocoa(date(2026, 11, 16), date(2026, 11, 17))
    assert db.upsert(df, "prices") == 2


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_roll_jump_only_flagged_in_expiry_month():
    """Roll jump only flagged in expiry month."""
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2026-01-02", "2026-12-31")
    rets = rng.normal(0, 0.01, len(idx))
    close = pd.Series(5000 * np.exp(np.cumsum(rets)), index=idx)
    jump_in_dec = pd.Timestamp("2026-12-15")
    jump_in_oct = pd.Timestamp("2026-10-15")
    close[close.index >= jump_in_oct] *= 1.15  # big jump outside an expiry month
    close[close.index >= jump_in_dec] *= 1.15  # big jump inside an expiry month
    flags = yahoo.flag_roll_jumps(close)
    assert flags[jump_in_dec] == 1
    assert flags[jump_in_oct] == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fetch_series_for_a_share(monkeypatch):
    """Fetch series for a share."""
    table = fake_history([85000.0, 85500.0], tz="Europe/Zurich")
    monkeypatch.setattr(yahoo.yf, "Ticker", lambda t: FakeTicker(table))
    df = yahoo.fetch_series(catalog.SERIES_BY_ID["lindt"], date(2026, 11, 16), date(2026, 11, 17))
    assert df.to_dict("records") == [
        {"date": "2026-11-16", "series_id": "lindt", "value": 85000.0},
        {"date": "2026-11-17", "series_id": "lindt", "value": 85500.0},
    ]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_only_one_roll_jump_per_month():
    """Only one roll jump per month."""
    idx = pd.bdate_range("2026-01-02", "2026-12-31")
    close = pd.Series(5000.0 * np.exp(np.cumsum(np.random.default_rng(1).normal(0, 0.01, len(idx)))), index=idx)
    close[close.index >= pd.Timestamp("2026-12-14")] *= 1.10
    close[close.index >= pd.Timestamp("2026-12-17")] *= 1.20  # larger move, same month
    flags = yahoo.flag_roll_jumps(close)
    assert flags["2026-12"].sum() == 1
    assert flags[pd.Timestamp("2026-12-17")] == 1


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_known_roll_day_is_flagged_besides_the_largest_jump(monkeypatch):
    """Decision P5: a second, hand-checked roll day in the same month is flagged too."""
    idx = pd.bdate_range("2026-01-02", "2026-12-31")
    noise = np.random.default_rng(1).normal(0, 0.01, len(idx))
    close = pd.Series(5000.0 * np.exp(np.cumsum(noise)),
                      index=idx)
    close[close.index >= pd.Timestamp("2026-12-17")] *= 1.20
    monkeypatch.setattr(yahoo, "KNOWN_ROLL_DAYS", ("2026-12-21",))
    flags = yahoo.flag_roll_jumps(close)
    assert flags[pd.Timestamp("2026-12-17")] == 1 and flags[pd.Timestamp("2026-12-21")] == 1
    assert flags["2026-12"].sum() == 2


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_may_2024_rolls_are_both_flagged_in_the_database():
    """Both jumps of May 2024 (13 and 16 May) are marked in data/cocoa.db."""
    import sqlite3
    from cocoa_risk import config
    with sqlite3.connect(config.DB_PATH) as conn:
        days = [d for (d,) in conn.execute(
            "SELECT date FROM prices WHERE is_roll_jump = 1 AND date LIKE '2024-05-%' ORDER BY date")]
    assert days == ["2024-05-13", "2024-05-16"]
