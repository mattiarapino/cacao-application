"""Tests for the calculations of the Overview page (cocoa_risk/home_logic.py). Made-up data only.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import pandas as pd
import pytest

from cocoa_risk import home_logic as hl


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _prices(rows: dict[str, float]) -> pd.DataFrame:
    """Daily prices: every business day of each month "YYYY-MM" gets the same close."""
    frames = []
    for month, close in rows.items():
        days = pd.bdate_range(month + "-01", pd.Timestamp(month + "-01") + pd.offsets.MonthEnd(0))
        frames.append(pd.DataFrame({"date": days, "close": close}))
    return pd.concat(frames, ignore_index=True)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _fx(rows: dict[str, float]) -> pd.Series:
    """FX series by date, from the same rows as _prices."""
    p = _prices(rows)
    return p.set_index("date")["close"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_timing_cost_uses_monthly_averages_and_fx():
    """Timing cost uses monthly averages and fx."""
    prices = _prices({"2023-01": 2000.0, "2024-12": 10000.0})
    fx = _fx({"2023-01": 0.9, "2024-12": 0.8})
    t = hl.timing_cost(prices, fx, 1000, "2023-01", "2024-12")
    assert t["chf_early"] == pytest.approx(1000 * 2000 * 0.9)
    assert t["chf_late"] == pytest.approx(1000 * 10000 * 0.8)
    assert t["extra_chf"] == pytest.approx(t["chf_late"] - t["chf_early"])
    assert t["factor"] == pytest.approx((10000 * 0.8) / (2000 * 0.9))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_timing_factor_does_not_depend_on_quantity():
    """Timing factor does not depend on quantity."""
    prices = _prices({"2023-01": 2000.0, "2024-12": 10000.0})
    fx = _fx({"2023-01": 0.9, "2024-12": 0.8})
    small = hl.timing_cost(prices, fx, 1, "2023-01", "2024-12")
    large = hl.timing_cost(prices, fx, 50_000, "2023-01", "2024-12")
    assert small["factor"] == pytest.approx(large["factor"])
    assert hl.timing_cost(prices, fx, 0, "2023-01", "2024-12")["chf_late"] == 0
    assert hl.timing_cost(prices, fx, -5, "2023-01", "2024-12")["chf_late"] == 0  # no negative tonnes


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_timing_cost_is_none_when_a_month_is_missing():
    """Timing cost is none when a month is missing."""
    prices = _prices({"2023-01": 2000.0})
    fx = _fx({"2023-01": 0.9, "2024-12": 0.8})
    assert hl.timing_cost(prices, fx, 10, "2023-01", "2024-12") is None
    assert hl.timing_cost(pd.DataFrame(columns=["date", "close"]), fx, 10, "2023-01", "2024-12") is None


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_block_widths_split_the_late_bar():
    """Block widths split the late bar."""
    widths = hl.block_widths(4.1)
    assert len(widths) == 5
    assert sum(widths) == pytest.approx(100)
    assert widths[0] == pytest.approx(100 / 4.1)
    assert hl.block_widths(0) == []


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_story_finds_calm_range_peak_and_last():
    """Price story finds calm range peak and last."""
    prices = _prices({"2021-05": 2500.0, "2022-03": 1800.0, "2024-12": 12000.0, "2026-11": 5400.0})
    s = hl.price_story(prices, 2000, 2022)
    assert (s["calm_low"], s["calm_high"]) == (1800.0, 2500.0)
    assert s["peak"] == 12000.0 and s["peak_date"] == date(2024, 12, 2)
    assert s["last"] == 5400.0 and s["last_date"] == date(2026, 11, 30)
    assert hl.price_story(pd.DataFrame(columns=["date", "close"]), 2000, 2022) is None


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_formatting():
    """Number, percent, price and date formats of the app."""
    assert hl.fmt_int(12565.4) == "12,565"
    assert hl.fmt_pct(-2.64) == "−2.6 %"
    assert hl.fmt_pct(58.9, 0) == "+59 %"
    assert hl.fmt_chf_millions(27_600_000) == "CHF 27.6 m"
    assert hl.fmt_day(date(2024, 12, 18)) == "18 Dec 2024"
    assert hl.month_label("2023-01") == "January 2023"
    assert hl.round_to(716.6, 100) == 700


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_season_label_within_and_across_years():
    """Season label within and across years."""
    assert hl.season_label(date(2026, 9, 1)) == "Aug–Oct 2026"
    assert hl.season_label(date(2026, 1, 1)) == "Dec 2025–Feb 2026"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_anomalies_and_sparkline():
    """Monthly anomalies and sparkline."""
    days = pd.date_range("2025-10-01", "2026-11-20")
    weather = pd.DataFrame({"date": days, "anomaly": range(len(days))})
    points = hl.monthly_anomalies(weather)
    assert len(points) == 12
    assert points[-1] == len(days) - 1  # newest value last
    img = hl.sparkline_img(points, "#353524", "#BAB5A0", "rain")
    assert img.startswith('<img class="crt-spark" alt="rain" src="data:image/svg+xml;base64,')
    assert hl.sparkline_img([1.0], "#353524", "#BAB5A0", "rain") == ""
    assert hl.monthly_anomalies(pd.DataFrame(columns=["date", "anomaly"])) == []
