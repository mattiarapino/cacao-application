"""Loader for Yahoo Finance via the yfinance package (R2-S1, R2-S8).

Loads the cocoa futures price CC=F (main series of the app, table "prices") and
the shares of Lindt & Sprüngli (LISN.SW) and Barry Callebaut (BARN.SW) (table
"series_values"). yfinance is an unofficial access to Yahoo data: it can break or
be rate-limited, so the app always keeps the last state in the database.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd
import yfinance as yf

from cocoa_risk.catalog import Series

# Plausible range for the cocoa price in USD per tonne; values outside are dropped.
PRICE_MIN, PRICE_MAX = 500.0, 20_000.0
# Months in which an ICE cocoa contract expires (March, May, July, September, December).
EXPIRY_MONTHS = {3, 5, 7, 9, 12}
# A roll jump is a daily move larger than this many rolling standard deviations ...
ROLL_SIGMA = 4.0
# ... measured over this many trading days.
ROLL_WINDOW = 60
# Contract rolls checked by hand that the rule above cannot find, because it keeps
# only one jump per month (decision P5, 26.11.2026). In May 2024 CC=F jumped twice:
# on 13 May (flagged by the rule) and on 16 May (−18.5 %). The International Cocoa
# Organization (2024, May) reports that prices moved sideways in the first half of
# May "as the May contract was approaching its expiry", so neither jump was a market
# move. After 16 May the price stayed at the new level, as after a contract change.
KNOWN_ROLL_DAYS: tuple[str, ...] = ("2024-05-16",)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_yahoo.py
def _history(ticker: str, start: date, end: date) -> pd.DataFrame:
    """Download daily prices of one ticker and clean the date index.

    Ticker.history is used instead of yf.download, because it always returns simple
    columns (Open, High, Low, Close, Volume) and never a MultiIndex.
    """
    hist = yf.Ticker(ticker).history(start=start.isoformat(),
                                     end=(end + timedelta(days=1)).isoformat(),  # end is exclusive
                                     interval="1d", auto_adjust=False)
    if hist is None or hist.empty:
        raise ValueError(f"Yahoo returned no data for {ticker}")
    hist = hist.copy()
    # Yahoo dates carry the exchange time zone; keep only the calendar day.
    index = pd.DatetimeIndex(hist.index)
    if index.tz is not None:
        index = index.tz_localize(None)
    hist.index = index.normalize()
    return hist[~hist.index.duplicated(keep="last")].sort_index()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_yahoo.py
def flag_roll_jumps(close: pd.Series) -> pd.Series:
    """Mark days on which CC=F probably jumped because of a contract change (R2-S1).

    CC=F always shows the nearest contract. When it expires, Yahoo switches to the
    next one and the price can jump although the market did not move. A day is
    flagged if it lies in an expiry month from the 10th on AND its daily log return
    is larger than ROLL_SIGMA rolling standard deviations of the previous days.
    A contract changes only once per expiry month, so only the largest such day of
    a month is kept (in March 2008 a real market crash hit two days of the same week).
    Days in KNOWN_ROLL_DAYS are always flagged (checked by hand, see above).
    The prices themselves are never changed; the flag is only shown in the chart.

    Args:
        close: Closing prices with a DatetimeIndex, sorted by date.

    Returns:
        Series of 0/1 with the same index.
    """
    log_ret = np.log(close).diff()
    # shift(1): the threshold only uses days before the day that is checked.
    threshold = ROLL_SIGMA * log_ret.rolling(ROLL_WINDOW, min_periods=20).std().shift(1)
    in_window = close.index.month.isin(EXPIRY_MONTHS) & (close.index.day >= 10)
    candidates = ((log_ret.abs() > threshold) & in_window).fillna(False)
    flags = pd.Series(0, index=close.index)
    if candidates.any():
        moves = log_ret.abs()[candidates]
        # Keep only the largest move per year and month.
        largest = moves.groupby([moves.index.year, moves.index.month]).idxmax()
        flags.loc[largest.to_numpy()] = 1
    known = close.index.isin(pd.to_datetime(list(KNOWN_ROLL_DAYS)))
    flags[known] = 1
    return flags


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_yahoo.py
def fetch_cocoa(start: date, end: date) -> pd.DataFrame:
    """Download CC=F for [start, end] in the layout of the table "prices".

    Roll jumps are flagged within the downloaded period. For a short update the
    flags are recomputed over the whole stored history afterwards (cocoa_risk/update.py).

    Returns:
        DataFrame with date, open, high, low, close, volume, is_roll_jump.
    """
    # Daily prices of the front-month cocoa future.
    hist = _history("CC=F", start, end)
    df = pd.DataFrame({
        "open": hist["Open"], "high": hist["High"], "low": hist["Low"],
        "close": hist["Close"], "volume": hist["Volume"],
    })
    # Drop implausible prices, then flag the contract roll jumps.
    df = df[df["close"].between(PRICE_MIN, PRICE_MAX)]
    df["is_roll_jump"] = flag_roll_jumps(df["close"])
    # Format for the database: whole-number volume, date as text.
    df["volume"] = df["volume"].fillna(0).astype("int64")
    df.insert(0, "date", df.index.strftime("%Y-%m-%d"))
    return df.reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_yahoo.py
def fetch_series(series: Series, start: date, end: date) -> pd.DataFrame:
    """Download the closing price of a further ticker (e.g. a share) for series_values.

    Args:
        series: Catalog entry with provider "yahoo"; remote_id is the ticker.

    Returns:
        DataFrame with date, series_id, value.
    """
    # Closing prices only; zero or negative values are errors in the feed.
    hist = _history(series.remote_id, start, end)
    close = hist["Close"].dropna()
    close = close[close > 0]
    return pd.DataFrame({
        "date": close.index.strftime("%Y-%m-%d"),
        "series_id": series.series_id,
        "value": close.to_numpy(dtype=float),
    })
