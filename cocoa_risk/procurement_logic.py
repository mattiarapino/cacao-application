"""Calculations of the Procurement page (views/procurement.py), without Streamlit.

Everything works on plain pandas tables, so each number on the page can be
checked by hand in tests/test_procurement_logic.py.

- Cost of a quantity today and in a price scenario (R4-S4).
- How often the price moved this much in the past: all overlapping windows of
  21, 63 or 126 trading days since 2000 (shares of past periods, not probabilities).
- Price and franc together: cost grid in CHF.
- Strategy replay on monthly means: buy all today, spread evenly, or wait.
- Purchase decisions: checks before saving, table with cost and the market of that day.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

HORIZONS: dict[int, int] = {1: 21, 3: 63, 6: 126}  # months -> trading days
FIRST_DATE: date = date(2000, 1, 3)                 # first CC=F close in the database
NOTE_MAX: int = 120


# ---------- Cost and scenario ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def cost(q: float, price: float, fx: float = 1.0) -> float:
    """Cost of q tonnes at a price per tonne, converted with fx (1.0 = no conversion)."""
    return q * price * fx


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def scenario(q: float, price: float, fx: float, change_pct: float) -> dict:
    """Cost today, cost after a price change of change_pct %, and the difference."""
    today = cost(q, price, fx)
    after = today * (1 + change_pct / 100)
    return {"today": today, "scenario": after, "diff": after - today}


# ---------- Past moves ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def historical_moves(closes: pd.Series, days: int) -> pd.Series:
    """Price change in % over every window of `days` trading days (windows overlap).

    Args:
        closes: Daily closes in date order.
        days: Window length in trading days (21, 63, 126).
    """
    s = closes.dropna().reset_index(drop=True)
    if len(s) <= days:
        return pd.Series(dtype=float)
    return ((s.shift(-days) / s - 1) * 100).dropna().reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def move_word(share: float) -> str:
    """How unusual a scenario is, from the share of past periods with a move this large."""
    if share < 5:
        return "extreme"
    if share < 20:
        return "uncommon"
    return "common"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def move_stats(moves: pd.Series, change_pct: float) -> dict:
    """Percentiles of the past moves and the share of periods at least as large as the scenario.

    Returns:
        Dict with p5, median, p95, n, share (in %, None for a change of 0) and word.
    """
    # No history: empty figures.
    if moves.empty:
        return {"p5": np.nan, "median": np.nan, "p95": np.nan, "n": 0, "share": None,
                "word": ""}
    # 5 %, 50 % and 95 % points of all past moves of this length.
    out = {"p5": float(moves.quantile(0.05)), "median": float(moves.median()),
           "p95": float(moves.quantile(0.95)), "n": int(len(moves)), "share": None, "word": ""}
    # How often a move at least this large happened, in the same direction.
    if change_pct > 0:
        out["share"] = float((moves >= change_pct).mean() * 100)
    elif change_pct < 0:
        out["share"] = float((moves <= change_pct).mean() * 100)
    if out["share"] is not None:
        out["word"] = move_word(out["share"])
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def histogram(moves: pd.Series, width: int = 5, lo: int = -50, hi: int = 50) -> pd.DataFrame:
    """Share of past moves per class of `width` %, with the edge classes "≤ lo" and "≥ hi".

    Returns:
        DataFrame with left, right, center (for the chart), label and share (in %, sums to 100).
    """
    n = len(moves)
    # Open bin on the left, fixed-width bins in between, open bin on the right.
    rows = [{"left": -np.inf, "right": lo, "center": lo - width / 2,
             "label": f"≤ −{abs(lo)} %", "share": (moves <= lo).sum()}]
    for left in range(lo, hi, width):
        right = left + width
        share = ((moves > left) & (moves < right)).sum() if left == lo else \
            ((moves >= left) & (moves < right)).sum()
        rows.append({"left": left, "right": right, "center": left + width / 2,
                     "label": f"{left} to {right} %", "share": share})
    rows.append({"left": hi, "right": np.inf, "center": hi + width / 2,
                 "label": f"≥ +{hi} %", "share": (moves >= hi).sum()})
    # Counts as shares of all moves in %.
    table = pd.DataFrame(rows)
    table["share"] = table["share"] / n * 100 if n else 0.0
    return table


# ---------- Price and franc ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def fx_grid(q: float, price_usd: float, chf_per_usd: float,
            price_steps=range(-40, 41, 10), fx_steps=range(-10, 11, 5)) -> pd.DataFrame:
    """Cost in CHF million for each pair of price change and USD/CHF change (in %).

    Returns:
        DataFrame with one row per USD/CHF change (highest first) and one column per
        price change.
    """
    base = cost(q, price_usd, chf_per_usd) / 1e6
    data = {p: [base * (1 + p / 100) * (1 + f / 100) for f in fx_steps] for p in price_steps}
    return pd.DataFrame(data, index=list(fx_steps)).iloc[::-1]


# ---------- Strategy replay ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def monthly_means(prices: pd.DataFrame) -> pd.Series:
    """Monthly mean close, complete months only.

    The newest month counts only if the newest close is from its last trading day.
    """
    if prices.empty:
        return pd.Series(dtype=float)
    # Monthly average close.
    s = prices.set_index("date")["close"]
    m = s.resample("MS").mean().dropna()
    # A running month is dropped: its average would mix in too few days.
    last = s.index.max()
    if last != last + pd.offsets.BMonthEnd(0):
        m = m[m.index < last.to_period("M").to_timestamp()]
    return m


STRATEGIES: tuple[str, ...] = ("today", "spread", "wait")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def strategy_replay(monthly: pd.Series, months: int) -> dict[str, dict]:
    """Replay every start month: extra cost of spreading or waiting against buying all at once.

    The cocoa is needed after `months` months; month 1 is the start month t (price =
    its monthly mean):
    - today: everything in month 1, 0 % (the reference),
    - spread: an equal part in each of the months 1 … months (t … t+months−1),
    - wait: everything in the last month (t+months−1).

    Returns:
        Per strategy a dict with p5, p25, median, p75, p95, worst (highest extra cost),
        best (lowest) and n (start months), all in %.
    """
    # One start per month that still has `months` months of data after it.
    values = monthly.to_numpy(float)
    n = len(values) - months + 1
    out = {}
    if months < 1 or n <= 0:
        return {k: {"n": 0} for k in STRATEGIES}
    # Cost change against buying at the start: spread over the months vs. all at the end.
    starts = values[:n]
    spread = np.array([values[i:i + months].mean() for i in range(n)]) / starts - 1
    wait = values[months - 1:months - 1 + n] / starts - 1
    # Percentiles, worst and best case per strategy.
    for name, r in (("today", np.zeros(n)), ("spread", spread * 100), ("wait", wait * 100)):
        q = np.percentile(r, [5, 25, 50, 75, 95])
        out[name] = {"p5": q[0], "p25": q[1], "median": q[2], "p75": q[3], "p95": q[4],
                     "worst": float(r.max()), "best": float(r.min()), "n": int(n)}
    return out


# ---------- Purchase decisions ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def validate_purchase(day: date | None, qty: float | None, price: float | None, note: str,
                      today: date) -> list[str]:
    """Plain-English problems with a purchase entry; an empty list means it can be saved.

    The price may be None: the close of that day is used then (decision B3).
    """
    # Collect every error message, so the form shows all of them at once.
    errors = []
    if day is None:
        errors.append("Pick the date of the purchase.")
    elif day > today:
        errors.append("The date lies in the future. Record purchases that were made.")
    elif day < FIRST_DATE:
        errors.append("The date must be on or after 3 Jan 2000, the first price in the data.")
    # Quantity, price and note checks.
    if qty is None or qty <= 0:
        errors.append("Enter a quantity above 0 tonnes.")
    if price is not None and price <= 0:
        errors.append("Enter a price above 0 USD/t, or leave it empty to use the close of that day.")
    if note and len(note) > NOTE_MAX:
        errors.append(f"The note is too long: at most {NOTE_MAX} characters.")
    return errors


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def _rate_on(fx: pd.Series, day: pd.Timestamp) -> float:
    """CHF per USD on a day, or the last day before it with a rate (NaN before the first)."""
    rates = fx.dropna().sort_index()
    return float(rates.asof(day)) if not rates.empty else np.nan


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def purchase_table(buys: pd.DataFrame, fx: pd.Series, last_close_usd: float,
                   last_fx: float, currency: str) -> pd.DataFrame:
    """One row per purchase: quantity, price paid, cost and the difference to today's price.

    Cost in CHF uses the rate of the purchase day; today's cost uses the newest rate.
    paid_vs_today = cost paid − cost of the same quantity today (+ = today is cheaper).

    Returns:
        DataFrame id, date, quantity_t, price_usd_t, cost, paid_vs_today, note.
    """
    cols = ["id", "date", "quantity_t", "price_usd_t", "cost", "paid_vs_today", "note"]
    if buys.empty:
        return pd.DataFrame(columns=cols)
    # Exchange rate of the purchase day and of today (1 for USD).
    b = buys.copy()
    b["date"] = pd.to_datetime(b["purchase_date"])
    rate_then = [(_rate_on(fx, d) if currency == "CHF" else 1.0) for d in b["date"]]
    rate_now = last_fx if currency == "CHF" else 1.0
    # Cost then, and what the same tonnes would cost at today's close.
    b["cost"] = b["quantity_t"] * b["price_usd_t"] * rate_then
    b["paid_vs_today"] = b["cost"] - b["quantity_t"] * last_close_usd * rate_now
    b["note"] = b["note"].fillna("")
    return b[cols].reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def purchase_totals(table: pd.DataFrame) -> dict:
    """Total quantity, quantity-weighted average price (USD/t), total cost and difference."""
    if table.empty:
        return {"count": 0, "tonnes": 0.0, "average_usd": np.nan, "cost": 0.0,
                "paid_vs_today": 0.0}
    # Sum of tonnes and cost; average price weighted by tonnes.
    tonnes = float(table["quantity_t"].sum())
    return {"count": len(table), "tonnes": tonnes,
            "average_usd": float((table["quantity_t"] * table["price_usd_t"]).sum() / tonnes),
            "cost": float(table["cost"].sum()),
            "paid_vs_today": float(table["paid_vs_today"].sum())}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def _signed(value: float, decimals: int = 0) -> str:
    """+20 / −13 with a real minus sign; a value that rounds to zero has no sign."""
    text = f"{value:+.{decimals}f}"
    return text[1:] if float(text) == 0 else text.replace("-", "−")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_procurement_logic.py
def market_context(dates: pd.Series, prices: pd.DataFrame, rain: pd.DataFrame,
                   enso: pd.DataFrame) -> list[str]:
    """Short market situation of each purchase day, computed from the stored data (decision B2).

    Price change over the 30 days before, rain in Côte d'Ivoire against normal
    (30 days, as on Supply) and the El Niño index known on that day (a season is
    published about one month after it ends, so the value of 2 months earlier).
    Missing data gives "–" instead of an error.
    """
    # Price, rain anomaly and El Niño as time series, for asof lookups.
    close = prices.set_index("date")["close"].sort_index() if not prices.empty else pd.Series(dtype=float)
    wet = rain.set_index("date")["anomaly"].sort_index() if not rain.empty else pd.Series(dtype=float)
    roni = enso.set_index("month")["roni"].sort_index() if not enso.empty else pd.Series(dtype=float)
    out = []
    # For each date: price change over 30 days, rain vs. normal, El Niño value.
    for d in pd.to_datetime(pd.Series(dates)):
        parts = []
        now, before = (close.asof(d), close.asof(d - pd.Timedelta(days=30))) if not close.empty \
            else (np.nan, np.nan)
        parts.append(f"Price {_signed((now / before - 1) * 100)} % in 30 d"
                     if pd.notna(now) and pd.notna(before) else "Price –")
        r = wet.asof(d) if not wet.empty and d >= wet.index[0] else np.nan
        parts.append(f"Rain CI {_signed(r)} %" if pd.notna(r) else "Rain CI –")
        # RONI is published about two months later: use the value known on that date.
        known = d - pd.DateOffset(months=2)
        e = roni.asof(known) if not roni.empty and known >= roni.index[0] else np.nan
        parts.append(f"El Niño {_signed(e, 1)}" if pd.notna(e) else "El Niño –")
        out.append(" · ".join(parts))
    return out
