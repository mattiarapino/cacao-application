"""Calculations behind the Price page (views/price.py), without any Streamlit code.

The page only shows what these functions return, so plain pytest can check every
number (tests/test_price_logic.py). All values are computed from the database,
so they are always the newest state after "Update data".

Stories: R2-S1 (contract rolls), R2-S3 (cross-check), R3-S1 (price chart),
R3-S7 (key figures), R4-S5 (purchases on the chart).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR: int = 252  # used to turn daily volatility into a yearly rate
MONTHS: tuple[str, ...] = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MIN_EVENT_GAP_DAYS: int = 3  # two events closer than this are shown as one


# ---------- Key figures ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def period_stats(df: pd.DataFrame) -> dict | None:
    """Key figures of the chosen period (R3-S7).

    Args:
        df: Daily prices with columns date and close, sorted by date.

    Returns:
        Dict with last, last_date, first, first_date, change_pct (last vs. first in %),
        high, high_date, low, low_date. None if there are no prices.
    """
    if df.empty:
        return None
    # First and last close of the period, plus its highest and lowest close.
    s = df.set_index("date")["close"]
    first, last = float(s.iloc[0]), float(s.iloc[-1])
    return {
        "first": first, "first_date": s.index[0].date(),
        "last": last, "last_date": s.index[-1].date(),
        "change_pct": (last / first - 1) * 100,
        "high": float(s.max()), "high_date": s.idxmax().date(),
        "low": float(s.min()), "low_date": s.idxmin().date(),
    }


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def daily_change_pct(df: pd.DataFrame) -> pd.Series:
    """Change of each close against the trading day before, in % (for the chart's hover)."""
    return df["close"].pct_change() * 100


# ---------- Events on the price chart ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
@dataclass(frozen=True)
class Event:
    """One numbered mark on the price chart.

    Attributes:
        n: Number shown in the square (1, 2, ... by date).
        date: Day of the mark.
        text: What happened.
        kind: "fixed" (text with source), "high" or "low" (found in the data).
        price: Close on that day (or the last trading day before it).
        source_key: Key in references.REFERENCES for fixed events, else None.
    """

    n: int
    date: date
    text: str
    kind: str
    price: float
    source_key: str | None = None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def events(df: pd.DataFrame, fixed: list[dict], high_text: str, low_text: str) -> list[Event]:
    """Marks for the chart: highest and lowest close of the period plus fixed events in it.

    Args:
        df: Daily prices of the chosen period (date, close), sorted by date.
        fixed: Fixed events, each a dict with date (ISO text), text and source.
        high_text, low_text: Texts for the computed highest and lowest close.

    Returns:
        Events sorted by date and numbered without gaps. If two events are less than
        MIN_EVENT_GAP_DAYS apart, only the first one in the order fixed, high, low
        is kept, so the squares never sit on top of each other.
    """
    if df.empty:
        return []
    s = df.set_index("date")["close"]
    first, last = s.index[0], s.index[-1]
    candidates: list[tuple[pd.Timestamp, str, str, float, str | None]] = []
    for item in fixed:
        day = pd.Timestamp(item["date"])
        if first <= day <= last:
            # The price of the last trading day up to the event day (weekends, holidays).
            candidates.append((day, item["text"], "fixed", float(s.asof(day)), item["source"]))
    candidates.append((s.idxmax(), high_text, "high", float(s.max()), None))
    if s.idxmin() != s.idxmax():
        candidates.append((s.idxmin(), low_text, "low", float(s.min()), None))

    kept: list[tuple[pd.Timestamp, str, str, float, str | None]] = []
    for cand in candidates:  # already in priority order: fixed, high, low
        if all(abs((cand[0] - k[0]).days) >= MIN_EVENT_GAP_DAYS for k in kept):
            kept.append(cand)
    kept.sort(key=lambda c: c[0])
    return [Event(i, c[0].date(), c[1], c[2], c[3], c[4]) for i, c in enumerate(kept, start=1)]


# ---------- Purchases (R4-S5) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def purchase_summary(buys: pd.DataFrame, fx: pd.Series, last_close: float, currency: str,
                     start: date | None, end: date) -> dict | None:
    """Purchases in the period, their quantity-weighted average price and today's price against it.

    Args:
        buys: queries.purchases() (purchase_date, quantity_t, price_usd_t).
        fx: Daily CHF per USD, date-indexed (queries.fx_chf_per_usd()).
        last_close: Newest close in the chosen currency.
        currency: "USD" or "CHF". CHF uses the rate of the purchase day (or the
            last day before it with a rate), like queries.price().
        start, end: The chosen period (start None = from the beginning).

    Returns:
        Dict with rows (DataFrame date, quantity_t, price, and id and note when buys
        has them), count, tonnes, average,
        last_close, diff_pct (today vs. average in %). None if there is no purchase
        in the period.
    """
    if buys.empty:
        return None
    # Keep only the purchases inside the chosen period, oldest first.
    b = buys.copy()
    b["date"] = pd.to_datetime(b["purchase_date"])
    lo = pd.Timestamp(start) if start is not None else b["date"].min()
    b = b[(b["date"] >= lo) & (b["date"] <= pd.Timestamp(end))].sort_values("date")
    if b.empty:
        return None
    # Prices are stored in USD/t; convert to CHF only if asked.
    b["price"] = b["price_usd_t"].astype(float)
    if currency == "CHF":
        rates = fx.dropna().sort_index()
        if rates.empty:
            return None
        # Rate of the purchase day, or of the last day before it with a rate.
        b["fx"] = [float(rates.asof(d)) for d in b["date"]]  # NaN before the first rate
        b["price"] = b["price"] * b["fx"]
        b = b.dropna(subset=["price"])
        if b.empty:
            return None
    # Weighted average price (by tonnes) against today's close.
    tonnes = float(b["quantity_t"].sum())
    average = float((b["price"] * b["quantity_t"]).sum() / tonnes)
    return {
        "rows": b[["date", "quantity_t", "price"]
                  + [c for c in ("id", "note") if c in b]].reset_index(drop=True),
        "count": len(b), "tonnes": tonnes, "average": average, "last_close": last_close,
        "diff_pct": (last_close / average - 1) * 100,
    }


# ---------- Volatility ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def volatility(df: pd.DataFrame, window: int = 30, exclude_rolls: bool = True) -> pd.Series:
    """Volatility over the last `window` trading days as a yearly rate in %.

    Standard deviation of the daily log returns over `window` returns, times the
    square root of 252 trading days, times 100. Returns on contract-roll days are
    left out (decision P1): the jump there is technical, not a market move. The
    window then simply reaches one trading day further back.

    Args:
        df: Daily prices (date, close, is_roll_jump) of the whole history, sorted.
        window: Number of daily returns per value.
        exclude_rolls: Leave out returns on days with is_roll_jump = 1.

    Returns:
        Series indexed by date; empty if there are fewer than `window` returns.
    """
    if len(df) < 2:
        return pd.Series(dtype=float, name="volatility")
    # Daily log returns; roll days are left out because their jump is technical.
    s = df.set_index("date")
    returns = np.log(s["close"] / s["close"].shift(1)).iloc[1:]
    if exclude_rolls and "is_roll_jump" in s:
        returns = returns[s["is_roll_jump"].iloc[1:] != 1]
    # Standard deviation over the window, scaled to a yearly rate in %.
    vol = returns.rolling(window).std() * np.sqrt(TRADING_DAYS_PER_YEAR) * 100
    return vol.dropna().rename("volatility")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def volatility_median(vol_all: pd.Series) -> float | None:
    """Median of the whole volatility history: a fixed yardstick, independent of the period."""
    return float(vol_all.median()) if not vol_all.empty else None


# ---------- Month by month ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def heatmap_years(start: date | None, end: date, first_data_year: int, min_years: int = 5
                  ) -> tuple[int, int]:
    """Years shown in the heatmap: those of the period, but at least `min_years`.

    Args:
        start: Start of the chosen period (None = from the beginning of the data).
        end: End of the chosen period.
        first_data_year: First year with data.

    Returns:
        (first_year, last_year).
    """
    last_year = end.year
    first_year = start.year if start is not None else first_data_year
    first_year = min(first_year, last_year - min_years + 1)
    return max(first_year, first_data_year), last_year


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def monthly_table(df_all: pd.DataFrame, first_year: int, last_year: int,
                  view: str = "change") -> dict:
    """Year x month table of monthly mean prices or their change against the month before.

    The change is computed on the whole history first, so January compares with the
    December before even if that year is not shown.

    Args:
        df_all: Daily prices (date, close) of the whole history.
        first_year, last_year: Years to show.
        view: "change" (in % vs. the month before) or "level" (monthly mean).

    Returns:
        Dict with table (DataFrame, index = years newest first, columns = MONTHS),
        avg and counts (per calendar month over the shown years; only for
        "change", else None) and partial ((year, month) of the newest month if it
        is not complete yet, else None).
    """
    empty = {"table": pd.DataFrame(columns=list(MONTHS)), "avg": None, "counts": None,
             "partial": None}
    if df_all.empty:
        return empty
    s = df_all.set_index("date")["close"]
    monthly = s.resample("MS").mean()
    values = monthly.pct_change(fill_method=None) * 100 if view == "change" else monthly
    values = values[(values.index.year >= first_year) & (values.index.year <= last_year)]
    if values.empty:
        return empty
    frame = pd.DataFrame({"year": values.index.year, "month": values.index.month, "v": values})
    table = frame.pivot(index="year", columns="month", values="v")
    table = table.reindex(index=range(last_year, first_year - 1, -1), columns=range(1, 13))
    table.columns = list(MONTHS)
    avg = counts = None
    if view == "change":
        avg, counts = table.mean(), table.count()
    # The newest month is still running if the last data day is before the last
    # business day of that month; it is marked "so far", not left out.
    last_day = s.index[-1]
    partial = None
    if last_day < last_day + pd.offsets.BMonthEnd(0):
        partial = (last_day.year, last_day.month)
    return {"table": table, "avg": avg, "counts": counts, "partial": partial}


# ---------- Cross-check with the IMF price (R2-S3) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def crosscheck_period(xc_all: pd.DataFrame, start: date | None, end: date,
                      min_months: int = 12) -> pd.DataFrame:
    """Months of the cross-check that belong to the period, but always at least `min_months`.

    The IMF publishes only monthly values, about 35 days after the month, so a short
    period would show one or two points or none (decision of 25.11.2026: at least
    12 months). A month counts if its first day lies between the first day of the
    start month and the end date; its mean is always over the whole month.

    Args:
        xc_all: queries.price_vs_imf() for the whole history.
        start, end: The chosen period (start None = from the beginning).
        min_months: Smallest number of months with an IMF value to show.

    Returns:
        The rows of xc_all to show, oldest first.
    """
    if xc_all.empty:
        return xc_all
    # Months of the period, never after its end.
    upto = xc_all[xc_all["month"] <= pd.Timestamp(end)]
    lo = (pd.Timestamp(start).to_period("M").to_timestamp() if start is not None
          else upto["month"].min())
    rows = upto[upto["month"] >= lo]
    # Short periods still show at least min_months months.
    if len(rows) < min_months:
        rows = upto.tail(min_months)
    return rows.reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def crosscheck_in_currency(xc: pd.DataFrame, fx: pd.Series, currency: str) -> pd.DataFrame:
    """Both monthly prices in the chosen currency; the difference in % stays the same.

    CHF uses the monthly mean of CHF per USD. Months without a rate are dropped.
    """
    if currency == "USD" or xc.empty:
        return xc
    rate = fx.resample("MS").mean().rename("fx")
    out = xc.merge(rate, left_on="month", right_index=True, how="inner")
    out["ccf_mean"] = out["ccf_mean"] * out["fx"]
    out["imf"] = out["imf"] * out["fx"]
    return out.drop(columns="fx").reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def crosscheck_stats(xc_all: pd.DataFrame, xc_period: pd.DataFrame, since: int = 2015,
                     band: float = 10.0) -> dict | None:
    """Key figures of the cross-check.

    Args:
        xc_all: queries.price_vs_imf() for the whole history (month, ccf_mean, imf, diff_pct).
        xc_period: The same for the shown months.
        since: First year of the long-run mean (fixed, so it matches docs/data_sources.md).
        band: Tolerance in % (target of R2-S3: less than 10 %).

    Returns:
        Dict with mean_abs (mean absolute difference since `since`), months_since,
        within_band (months since `since` with |difference| <= band), largest and
        largest_month (biggest absolute difference in the shown months, with sign),
        latest and latest_month (newest month with an IMF value). None without data.
    """
    if xc_all.empty:
        return None
    # Mean absolute difference and share of months within the band since `since`.
    recent = xc_all[xc_all["month"].dt.year >= since]
    out: dict = {
        "mean_abs": float(recent["diff_pct"].abs().mean()) if not recent.empty else None,
        "months_since": len(recent),
        "within_band": int((recent["diff_pct"].abs() <= band).sum()),
        "largest": None, "largest_month": None,
    }
    # Largest difference inside the shown period.
    if not xc_period.empty:
        i = xc_period["diff_pct"].abs().idxmax()
        out["largest"] = float(xc_period.loc[i, "diff_pct"])
        out["largest_month"] = xc_period.loc[i, "month"].date()
    # Newest month for the "latest" figure.
    last = xc_all.iloc[-1]
    out["latest"], out["latest_month"] = float(last["diff_pct"]), last["month"].date()
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_price_logic.py + test_app.py
def crosscheck_csv(xc: pd.DataFrame, currency: str) -> bytes:
    """The shown cross-check months as CSV with units in the column names (R4-S6)."""
    unit = f"{currency}/t"
    # Column names carry their units; values rounded for the download.
    out = pd.DataFrame({
        "Month": xc["month"].dt.strftime("%Y-%m"),
        f"CC=F [{unit}]": xc["ccf_mean"].round(1),
        f"IMF [{unit}]": xc["imf"].round(1),
        "Difference [%]": xc["diff_pct"].round(2),
    })
    return out.to_csv(index=False).encode("utf-8")
