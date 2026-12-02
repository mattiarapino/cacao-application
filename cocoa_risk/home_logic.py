"""Calculations behind the Overview page (views/home.py), without any Streamlit code.

The page only shows what these functions return. Keeping the arithmetic here makes
it easy to test with plain pytest (tests/test_home_logic.py) and keeps the page
code short. Every number is computed from the data in the database, so the page is
always up to date after "Update data" (content rule: no hard-coded market values).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import base64
from datetime import date

import pandas as pd

# Month abbreviations for the El Niño season label ("Aug–Oct 2026").
_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


# ---------- Formatting (English number style, as on all pages) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def fmt_int(value: float) -> str:
    """12565.4 -> "12,565"."""
    return f"{value:,.0f}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def fmt_pct(value: float, decimals: int = 1) -> str:
    """Signed percentage with a real minus sign: -2.65 -> "−2.6 %", 58.9 -> "+58.9 %"."""
    text = f"{value:+.{decimals}f} %"
    return text.replace("-", "−")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def fmt_chf_millions(value: float) -> str:
    """27_600_000 -> "CHF 27.6 m"."""
    return f"CHF {value / 1e6:,.1f} m"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def fmt_day(day: date) -> str:
    """date(2024, 12, 18) -> "18 Dec 2024" (unambiguous in every country)."""
    return f"{day.day} {_MONTHS[day.month - 1]} {day.year}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def month_label(month: str) -> str:
    """"2023-01" -> "January 2023"."""
    return pd.Timestamp(month + "-01").strftime("%B %Y")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def season_label(center_month: date) -> str:
    """Three-month season around a centre month: date(2026, 9, 1) -> "Aug–Oct 2026".

    NOAA reports the El Niño index (RONI) as a running three-month mean; the
    database stores the middle month of each season.
    """
    mid = pd.Timestamp(center_month)
    first, last = mid - pd.DateOffset(months=1), mid + pd.DateOffset(months=1)
    if first.year == last.year:
        return f"{_MONTHS[first.month - 1]}–{_MONTHS[last.month - 1]} {last.year}"
    return f"{_MONTHS[first.month - 1]} {first.year}–{_MONTHS[last.month - 1]} {last.year}"


# ---------- Price chart and its sentence ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def monthly_mean(values: pd.Series, month: str) -> float | None:
    """Average of a date-indexed series in one month ("YYYY-MM"), None if the month has no data."""
    if values.empty:
        return None
    in_month = values[values.index.strftime("%Y-%m") == month]
    return float(in_month.mean()) if not in_month.empty else None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def price_story(prices: pd.DataFrame, calm_from: int, calm_to: int) -> dict | None:
    """Numbers for the sentence under the price chart.

    Args:
        prices: Daily prices with columns date and close (queries.price()).
        calm_from, calm_to: The calm years before the price shock (e.g. 2000 and 2022).

    Returns:
        Dict with calm_low and calm_high (lowest and highest monthly average in the
        calm years), peak and peak_date (highest daily close), last and last_date
        (newest close). None if there are no prices at all.
    """
    if prices.empty:
        return None
    # Monthly averages for the calm years, plus the all-time peak and the last close.
    s = prices.set_index("date")["close"]
    monthly = s.resample("MS").mean().dropna()
    calm = monthly[(monthly.index.year >= calm_from) & (monthly.index.year <= calm_to)]
    peak_day = s.idxmax()
    return {
        "calm_low": float(calm.min()) if not calm.empty else None,
        "calm_high": float(calm.max()) if not calm.empty else None,
        "peak": float(s.max()),
        "peak_date": peak_day.date(),
        "last": float(s.iloc[-1]),
        "last_date": s.index[-1].date(),
    }


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def round_to(value: float, step: int) -> int:
    """Round for running text: round_to(716.6, 100) -> 700."""
    return int(round(value / step) * step)


# ---------- "What timing costs" ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def timing_cost(prices: pd.DataFrame, chf_per_usd: pd.Series, tonnes: float,
                early: str, late: str) -> dict | None:
    """Cost of the same quantity bought in an early and in a late month, in CHF.

    Monthly averages are used instead of single days, so the result does not hinge
    on one lucky or unlucky trading day (decision Mattia, 24.11.2026). The CHF value
    uses the average exchange rate of the same month.

    Args:
        prices: Daily prices with columns date and close (USD per tonne).
        chf_per_usd: Daily CHF per USD, date-indexed (queries.fx_chf_per_usd()).
        tonnes: Quantity in tonnes (0 or more).
        early, late: The two months as "YYYY-MM".

    Returns:
        Dict with usd_early, usd_late (USD/t), chf_early, chf_late (total CHF),
        extra_chf (late minus early) and factor (late / early, in CHF).
        None if a month has no price or exchange rate.
    """
    if prices.empty:
        return None
    s = prices.set_index("date")["close"]
    usd_early, usd_late = monthly_mean(s, early), monthly_mean(s, late)
    fx_early, fx_late = monthly_mean(chf_per_usd, early), monthly_mean(chf_per_usd, late)
    if None in (usd_early, usd_late, fx_early, fx_late):
        return None
    tonnes = max(0.0, float(tonnes))
    chf_early, chf_late = tonnes * usd_early * fx_early, tonnes * usd_late * fx_late
    return {
        "usd_early": usd_early,
        "usd_late": usd_late,
        "chf_early": chf_early,
        "chf_late": chf_late,
        "extra_chf": chf_late - chf_early,
        # The factor does not depend on the quantity, so it is computed per tonne.
        "factor": (usd_late * fx_late) / (usd_early * fx_early),
    }


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def block_widths(factor: float) -> list[float]:
    """Widths (in % of the bar) of the blocks for the late purchase.

    The late bar is 100 % wide and split into blocks of the early cost: a factor of
    4.1 gives four full blocks and one of 0.1. The first block is the early cost,
    the others are the extra cost of buying later.
    """
    if factor <= 0:
        return []
    # One full block per unit of the factor, the rest as a narrower last block.
    unit = 100 / factor
    widths, rest = [], factor
    while rest > 1e-6:
        part = min(1.0, rest)
        widths.append(unit * part)
        rest -= part
    return widths


# ---------- "The market today" ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def monthly_anomalies(weather: pd.DataFrame, months: int = 12) -> list[float]:
    """Rain vs. normal (%) at the end of each of the last months, oldest first.

    Args:
        weather: queries.weather() result with columns date and anomaly.
        months: Number of points for the small line.
    """
    if weather.empty:
        return []
    s = weather.set_index("date")["anomaly"].dropna()
    return [float(v) for v in s.resample("ME").last().dropna().tail(months)]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_home_logic.py + test_app.py
def sparkline_img(values: list[float], color: str, line_color: str, label: str) -> str:
    """Small line chart as an <img> tag: the values as a line, zero (= normal) dashed.

    st.html removes inline <svg> elements, so the SVG is embedded as a data URI,
    like the icon in the header (cocoa_risk/layout.py).

    Args:
        values: Points from oldest to newest (e.g. monthly_anomalies()).
        color: Colour of the line and the last point.
        line_color: Colour of the dashed zero line.
        label: Text for screen readers (alt attribute).
    """
    if len(values) < 2:
        return ""
    # Size of the drawing; the y scale is symmetric around zero.
    width, height, pad = 200, 36, 3
    limit = max(25.0, max(abs(v) for v in values))  # same scale up and down
    # Point coordinates, then one SVG path through them.
    xs = [pad + i * (width - 2 * pad) / (len(values) - 1) for i in range(len(values))]
    ys = [height / 2 - v / limit * (height / 2 - pad) for v in values]
    path = "".join(f"{'L' if i else 'M'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(zip(xs, ys)))
    # Dashed zero line plus the value line.
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'preserveAspectRatio="none">'
        f'<line x1="0" x2="{width}" y1="{height / 2}" y2="{height / 2}" stroke="{line_color}" '
        f'stroke-dasharray="3 3" vector-effect="non-scaling-stroke"/>'
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.8" '
        f'vector-effect="non-scaling-stroke"/></svg>'
    )
    # As an <img> data URI, because st.html removes inline SVG.
    data = base64.b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="crt-spark" alt="{label}" src="data:image/svg+xml;base64,{data}">'
