"""Calculations of the Compare page (views/compare.py), without Streamlit.

Everything works on plain pandas tables, so each number on the page can be
checked by hand in tests/test_compare_logic.py.

- Choice of series: up to 3 places, each series keeps its place (colour) while chosen.
- Chart 3: index to 100, values for the legend, CSV table.
- Correlation with cocoa on monthly means: month-to-month changes (default) or levels,
  only months both series have, at least 24 months for a firm result (decision C6).
- Episodes, time delay (lag) and rolling correlation for the detail view.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date
from itertools import combinations
from typing import Sequence

import numpy as np
import pandas as pd

COCOA: str = "cocoa_close"
MAX_SERIES: int = 3
NO_LINK: float = 0.2        # |r| below this: no meaningful link
MIN_MONTHS: int = 24        # fewer months: the result is shown as uncertain (C6)
WINDOW: int = 24            # months of the rolling correlation
MIN_WINDOW: int = 18        # a window needs at least this many months


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def _signed(value: float, decimals: int) -> str:
    """+0.21 / −0.38 with a real minus sign; a value that rounds to zero has no sign."""
    text = f"{value:+.{decimals}f}"
    return text[1:] if float(text) == 0 else text.replace("-", "−")


# ---------- Choice of series (places 0, 1, 2) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def _free_place(slots: dict[str, int], max_n: int) -> int:
    """Lowest place that no chosen series holds."""
    return min(set(range(max_n)) - set(slots.values()))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def apply_pick(current: Sequence[str], slots: dict[str, int], category_sel: Sequence[str],
               category: Sequence[str], max_n: int = MAX_SERIES
               ) -> tuple[list[str], dict[str, int], bool]:
    """New choice after a click in one category.

    Args:
        current: Chosen series in order of choice.
        slots: Series -> place (0, 1, 2); the place gives colour and line style.
        category_sel: What the category's pills show as selected after the click.
        category: All series of this category.
        max_n: Most series at the same time.

    Returns:
        (new choice, new places, warn). warn is True if a series was refused because
        all places were taken; the choice then stays as it was.
    """
    # Keep the place (colour slot) of every series that stays selected.
    chosen = list(current)
    places = {k: v for k, v in slots.items() if k in chosen}
    # Series of this category that were removed or added by the pick.
    before = [s for s in chosen if s in category]
    removed = [s for s in before if s not in category_sel]
    added = [s for s in category_sel if s not in before]
    for sid in removed:
        chosen.remove(sid)
        places.pop(sid, None)
    # Too many series: keep the old selection and report it.
    if len(chosen) + len(added) > max_n:
        return list(current), {k: v for k, v in slots.items() if k in current}, True
    # New series get the first free colour slot.
    for sid in added:
        places[sid] = _free_place(places, max_n)
        chosen.append(sid)
    return chosen, places, False


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def remove(current: Sequence[str], slots: dict[str, int], sid: str
           ) -> tuple[list[str], dict[str, int]]:
    """Take one series out; its place becomes free."""
    return [s for s in current if s != sid], {k: v for k, v in slots.items() if k != sid}


# ---------- Chart 3 ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def index_to_100(wide: pd.DataFrame, crosses_zero: Sequence[str]) -> pd.DataFrame:
    """Every series that stays above zero divided by its first value in the period, times 100.

    Series that cross zero stay absolute (shown in their own strip).
    """
    out = wide.copy()
    # Each series divided by its first positive value; series crossing zero stay raw.
    for col in out.columns:
        if col in crosses_zero:
            continue
        first = out[col].dropna()
        if not first.empty and first.iloc[0] > 0:
            out[col] = out[col] / first.iloc[0] * 100
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def legend_values(wide: pd.DataFrame, ids: Sequence[str], mode: str,
                  crosses_zero: Sequence[str], units: dict[str, str]) -> dict[str, tuple[str, str]]:
    """Value and small note for the legend line of each series.

    Indexed, series above zero: change over the period ("+113 %", "in period").
    Otherwise the newest value with its unit ("5,444 USD/t", "latest").
    """
    out = {}
    # Per series: change in % (index view) or the latest value with its unit.
    for sid in ids:
        s = wide[sid].dropna() if sid in wide else pd.Series(dtype=float)
        if s.empty:
            out[sid] = ("–", "no data in period")
        elif mode == "index" and sid not in crosses_zero:
            out[sid] = (f"{_signed((s.iloc[-1] / s.iloc[0] - 1) * 100, 0)} %", "in period")
        else:
            v = s.iloc[-1]
            decimals = 0 if abs(v) >= 100 else 2
            text = f"{v:,.{decimals}f}" if v >= 0 else "−" + f"{-v:,.{decimals}f}"
            out[sid] = (f"{text} {units[sid]}", "latest")
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def export_table(wide: pd.DataFrame, ids: Sequence[str], labels: dict[str, str],
                 indexed: Sequence[str] = (), base_text: str = "") -> pd.DataFrame:
    """The chart's data as a table with "Name [unit]" columns (R4-S6).

    Args:
        wide: Date-indexed values (absolute or indexed).
        ids: Series in the order of the columns.
        labels: Series -> "Name [unit]".
        indexed: Series whose values are indexed; their column reads
            "Name [index, <base_text>]", e.g. "Coffee (Arabica) [index, 26 Nov 2021 = 100]".
        base_text: Base of the index, e.g. "26 Nov 2021 = 100".
    """
    table = pd.DataFrame({"Date": wide.index.strftime("%Y-%m-%d")})
    for sid in ids:
        label = labels[sid]
        if sid in indexed:
            label = label.rsplit(" [", 1)[0] + f" [index, {base_text}]"
        table[label] = wide[sid].to_numpy()
    return table


# ---------- Monthly changes and correlation ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def changes(monthly: pd.DataFrame, crosses_zero: Sequence[str]) -> pd.DataFrame:
    """Month-to-month change: % for series above zero, difference for series that cross zero."""
    out = {}
    for col in monthly.columns:
        s = monthly[col].dropna()
        out[col] = s.diff() if col in crosses_zero else s.pct_change() * 100
    return pd.DataFrame(out).reindex(monthly.index)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def _window(table: pd.DataFrame, start: date | None, end: date | None) -> pd.DataFrame:
    """Months whose first day lies within [start, end] (start None: from the beginning)."""
    lo = pd.Timestamp(start) if start else table.index.min()
    hi = pd.Timestamp(end) if end else table.index.max()
    return table[(table.index >= lo) & (table.index <= hi)]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def _base(monthly: pd.DataFrame, basis: str, crosses_zero: Sequence[str]) -> pd.DataFrame:
    """Monthly changes or the levels themselves."""
    return changes(monthly, crosses_zero) if basis == "changes" else monthly


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def correlations_with_cocoa(monthly: pd.DataFrame, start: date | None, end: date | None,
                            basis: str, crosses_zero: Sequence[str]) -> pd.DataFrame:
    """Pearson correlation of every series with cocoa, on the months both have.

    Returns:
        DataFrame series_id, r, months, uncertain (fewer than 24 months), sorted by r
        from high to low. Series without any common month are left out.
    """
    # Monthly levels or changes of the chosen period.
    data = _window(_base(monthly, basis, crosses_zero), start, end)
    rows = []
    # Pearson correlation of each series with cocoa; fewer than MIN_MONTHS is marked uncertain.
    for sid in data.columns:
        if sid == COCOA:
            continue
        pair = data[[COCOA, sid]].dropna()
        if len(pair) < 3:
            continue
        r = pair[COCOA].corr(pair[sid])
        if np.isnan(r):
            continue
        rows.append({"series_id": sid, "r": float(r), "months": len(pair),
                     "uncertain": len(pair) < MIN_MONTHS})
    out = pd.DataFrame(rows, columns=["series_id", "r", "months", "uncertain"])
    return out.sort_values("r", ascending=False, ignore_index=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def strongest_pair(monthly: pd.DataFrame, start: date | None, end: date | None,
                   crosses_zero: Sequence[str]) -> tuple[str, str, float] | None:
    """Pair of other series (cocoa left out) with the largest |r| of their monthly changes."""
    # Monthly changes without cocoa itself.
    data = _window(changes(monthly, crosses_zero), start, end).drop(columns=[COCOA],
                                                                      errors="ignore")
    best = None
    # Try every pair and keep the one with the largest absolute correlation.
    for a, b in combinations(data.columns, 2):
        pair = data[[a, b]].dropna()
        if len(pair) < MIN_MONTHS:
            continue
        r = pair[a].corr(pair[b])
        if not np.isnan(r) and (best is None or abs(r) > abs(best[2])):
            best = (a, b, float(r))
    return best


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def strength_word(r: float) -> str:
    """Plain word for the size of a correlation."""
    # Thresholds on |r| for the word used on the page.
    size = abs(r)
    if size < NO_LINK:
        return "no meaningful link"
    if size < 0.4:
        return "a weak link"
    if size < 0.6:
        return "a moderate link"
    return "a strong link"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def verdict(rows: pd.DataFrame, basis: str) -> dict:
    """Key result of the correlation list.

    Returns:
        Dict with count (series with no meaningful link, or with |r| >= 0.5 on levels),
        total, strongest series_id and its r.
    """
    if rows.empty:
        return {"count": 0, "total": 0, "strongest": None, "r": float("nan")}
    # Strongest series, and how many series show (no) link depending on the basis.
    top = rows.loc[rows["r"].abs().idxmax()]
    if basis == "changes":
        count = int((rows["r"].abs() < NO_LINK).sum())
    else:
        count = int((rows["r"].abs() >= 0.5).sum())
    return {"count": count, "total": len(rows), "strongest": top["series_id"],
            "r": float(top["r"])}


# ---------- Episodes ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def episode_changes(monthly: pd.DataFrame, start_month: pd.Timestamp, end_month: pd.Timestamp,
                    crosses_zero: Sequence[str]) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Change of every series between two monthly means.

    Returns:
        (changes, zero, missing): changes = series_id, change_pct for series above zero
        (cocoa first, then from high to low); zero = series_id, start, end for series
        that cross zero; missing = series without a value in the start or end month.
    """
    rows, zero, missing = [], [], []
    # Change between the two months; series crossing zero are listed with start and end value.
    for sid in monthly.columns:
        a = monthly[sid].get(start_month, np.nan)
        b = monthly[sid].get(end_month, np.nan)
        if pd.isna(a) or pd.isna(b):
            missing.append(sid)
        elif sid in crosses_zero:
            zero.append({"series_id": sid, "start": float(a), "end": float(b)})
        else:
            rows.append({"series_id": sid, "change_pct": (b / a - 1) * 100})
    # Cocoa first, then the others from largest to smallest change.
    table = pd.DataFrame(rows, columns=["series_id", "change_pct"])
    cocoa = table[table["series_id"] == COCOA]
    rest = table[table["series_id"] != COCOA].sort_values("change_pct", ascending=False)
    return (pd.concat([cocoa, rest], ignore_index=True),
            pd.DataFrame(zero, columns=["series_id", "start", "end"]), missing)


# ---------- Detail: time delay and rolling correlation ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def lagged_pairs(chg: pd.DataFrame, sid: str, lag: int, start: date | None,
                 end: date | None) -> pd.DataFrame:
    """Change of the series `lag` months earlier (x) against the cocoa change (y), per month.

    Returns:
        DataFrame indexed by the cocoa month with x and y; months without both are left out.
    """
    pairs = pd.DataFrame({"x": chg[sid].shift(lag), "y": chg[COCOA]})
    return _window(pairs, start, end).dropna()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def rolling_corr(chg: pd.DataFrame, sid: str, lag: int, window: int = WINDOW,
                 min_months: int = MIN_WINDOW) -> pd.Series:
    """Correlation over a moving window of months, for the series `lag` months earlier."""
    x = chg[sid].shift(lag)
    y = chg[COCOA]
    both = pd.DataFrame({"x": x, "y": y}).dropna()
    if both.empty:
        return pd.Series(dtype=float)
    both = both.asfreq("MS")
    return both["y"].rolling(window, min_periods=min_months).corr(both["x"]).dropna()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def detail_sentence(name: str, r: float, months: int, lag: int, period_text: str) -> str:
    """Sentence under the detail settings, e.g. "Over the last 5 years, … show a weak link …"."""
    # Optional lag, strength word and r, then what the sign means.
    delay = "" if lag == 0 else f" ({lag} month{'s' if lag > 1 else ''} earlier)"
    word = strength_word(r)
    text = (f"Over {period_text}, {name}{delay} and cocoa show {word}: r = {_signed(r, 2)} "
            f"over {months} months.")
    if abs(r) < NO_LINK:
        return text + " Knowing this series does not help to predict the next cocoa move."
    if r > 0:
        return text + " When this series went up, cocoa tended to go up as well."
    return text + " When this series went up, cocoa tended to go down."


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_compare_logic.py
def fit_line(x: pd.Series, y: pd.Series) -> tuple[float, float] | None:
    """Slope and intercept of the least-squares line (numpy.polyfit, degree 1)."""
    if len(x) < 3 or x.nunique() < 2:
        return None
    slope, intercept = np.polyfit(x.to_numpy(float), y.to_numpy(float), 1)
    return float(slope), float(intercept)
