"""Unit tests for cocoa_risk/price_logic.py: every number of the Price page, checked by hand.

Small example tables with values that can be recalculated on paper (plan Price 8.1).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import math
from datetime import date

import numpy as np
import pandas as pd
import pytest

from cocoa_risk import price_logic as pl


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _prices(closes, start="2026-01-05", rolls=()):
    """Price table on business days; `rolls` are the row numbers flagged as roll jumps."""
    days = pd.bdate_range(start, periods=len(closes))
    return pd.DataFrame({"date": days, "close": [float(c) for c in closes],
                         "is_roll_jump": [1 if i in rolls else 0 for i in range(len(closes))]})


# ---------- period_stats ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_period_stats_high_low_and_change():
    """Period stats high low and change."""
    s = pl.period_stats(_prices([100, 120, 90, 110, 105]))
    assert s["first"] == 100 and s["last"] == 105
    assert s["change_pct"] == pytest.approx(5.0)
    assert (s["high"], s["high_date"]) == (120, date(2026, 1, 6))
    assert (s["low"], s["low_date"]) == (90, date(2026, 1, 7))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_period_stats_one_row_and_empty():
    """Period stats one row and empty."""
    assert pl.period_stats(_prices([100]))["change_pct"] == 0
    assert pl.period_stats(_prices([])) is None


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_daily_change():
    """daily_change gives the change against the previous trading day in %."""
    change = pl.daily_change_pct(_prices([100, 110, 99]))
    assert math.isnan(change[0])
    assert change[1] == pytest.approx(10) and change[2] == pytest.approx(-10)


# ---------- events ----------
FIXED = [{"date": "2026-01-09", "text": "fixed inside", "source": "icco_2025"},
         {"date": "2025-01-01", "text": "fixed outside", "source": "icco_2017"}]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_events_high_low_fixed_numbered_by_date():
    """Events high low fixed numbered by date."""
    df = _prices([100, 130, 110, 120, 125, 90, 100, 105])  # 5 Jan to 14 Jan 2026
    ev = pl.events(df, FIXED, "high", "low")
    assert [(e.n, e.kind) for e in ev] == [(1, "high"), (2, "fixed"), (3, "low")]
    assert ev[0].date == date(2026, 1, 6) and ev[0].price == 130
    assert ev[1].price == 125 and ev[1].source_key == "icco_2025"
    assert ev[2].date == date(2026, 1, 12) and ev[2].price == 90
    assert all(e.text != "fixed outside" for e in ev)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_events_closer_than_three_days_show_one():
    # High on 6 Jan is one day before the fixed event on 7 Jan: only the fixed one stays.
    """Events closer than three days show one."""
    df = _prices([100, 130, 110, 120, 125, 125, 125, 125, 125, 125, 80])
    fixed = [{"date": "2026-01-07", "text": "fixed", "source": "icco_2025"}]
    ev = pl.events(df, fixed, "high", "low")
    assert [e.kind for e in ev] == ["fixed", "low"]
    assert [e.n for e in ev] == [1, 2]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_events_weekend_fixed_event_uses_last_trading_day():
    """Events weekend fixed event uses last trading day."""
    df = _prices([100, 101, 102, 103, 104, 105, 106])  # 5 to 13 Jan; 10 Jan is a Saturday
    ev = pl.events(df, [{"date": "2026-01-10", "text": "sat", "source": "x"}], "h", "l")
    assert [e for e in ev if e.kind == "fixed"][0].price == 104  # Friday 9 Jan


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_events_empty():
    """events returns nothing for an empty price table."""
    assert pl.events(_prices([]), FIXED, "h", "l") == []


# ---------- purchases ----------
BUYS = pd.DataFrame({"purchase_date": pd.to_datetime(["2026-01-05", "2026-02-02", "2025-06-01"]),
                     "quantity_t": [2000.0, 1000.0, 500.0], "price_usd_t": [8000.0, 5000.0, 1.0]})


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchase_summary_weighted_average():
    """Purchase summary weighted average."""
    r = pl.purchase_summary(BUYS, pd.Series(dtype=float), 6300.0, "USD", date(2026, 1, 1),
                            date(2026, 3, 1))
    # 2,000 t at 8,000 and 1,000 t at 5,000 -> 7,000; the 2025 purchase is outside the period.
    assert r["count"] == 2 and r["tonnes"] == 3000 and r["average"] == pytest.approx(7000)
    assert r["diff_pct"] == pytest.approx(-10.0)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchase_summary_chf_uses_rate_of_purchase_day():
    """Purchase summary chf uses rate of purchase day."""
    fx = pd.Series([0.9, 0.8], index=pd.to_datetime(["2026-01-02", "2026-02-02"]))
    r = pl.purchase_summary(BUYS, fx, 5000.0, "CHF", date(2026, 1, 1), date(2026, 3, 1))
    # 8,000 x 0.9 (rate of 2 Jan, the last before 5 Jan) and 5,000 x 0.8.
    assert list(r["rows"]["price"]) == pytest.approx([7200, 4000])
    assert r["average"] == pytest.approx((2000 * 7200 + 1000 * 4000) / 3000)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchase_summary_none():
    """purchase_summary returns None without purchases in the period."""
    assert pl.purchase_summary(BUYS.iloc[0:0], pd.Series(dtype=float), 1, "USD", None,
                               date(2026, 3, 1)) is None
    assert pl.purchase_summary(BUYS, pd.Series(dtype=float), 1, "USD", date(2027, 1, 1),
                               date(2027, 3, 1)) is None


# ---------- volatility ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_volatility_constant_returns_is_zero():
    """Volatility constant returns is zero."""
    closes = [100 * 1.01 ** i for i in range(40)]
    vol = pl.volatility(_prices(closes), window=30)
    assert len(vol) == 10 and np.allclose(vol, 0)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_volatility_matches_hand_calculation():
    """Volatility matches hand calculation."""
    closes = [100, 102, 101, 103, 102]
    vol = pl.volatility(_prices(closes), window=4)
    r = np.log(np.array(closes[1:]) / np.array(closes[:-1]))
    assert vol.iloc[-1] == pytest.approx(r.std(ddof=1) * math.sqrt(252) * 100)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_volatility_leaves_out_roll_days():
    """Volatility leaves out roll days."""
    closes = [100, 101, 100, 80, 81, 80]  # the jump to 80 on day 3 is a contract roll
    with_roll = pl.volatility(_prices(closes), window=3, exclude_rolls=False)
    without = pl.volatility(_prices(closes, rolls={3}), window=3)
    r = np.log(np.array(closes[1:]) / np.array(closes[:-1]))
    clean = np.delete(r, 2)  # the return on the roll day
    assert without.iloc[-1] == pytest.approx(clean[-3:].std(ddof=1) * math.sqrt(252) * 100)
    assert without.iloc[-1] < with_roll.iloc[-1]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_volatility_too_short_is_empty():
    """Volatility too short is empty."""
    assert pl.volatility(_prices(range(100, 130)), window=30).empty  # 29 returns
    assert pl.volatility_median(pd.Series(dtype=float)) is None


# ---------- monthly table ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _two_years():
    """Two years of daily prices that are constant within each month."""
    days = pd.bdate_range("2024-01-01", "2025-12-31")
    # Constant price per month: 100 in Jan 2024, +1 every month.
    close = [100.0 + (d.year - 2024) * 12 + d.month - 1 for d in days]
    return pd.DataFrame({"date": days, "close": close})


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_table_change_and_avg():
    """Monthly table change and avg."""
    h = pl.monthly_table(_two_years(), 2024, 2025, "change")
    t = h["table"]
    assert list(t.index) == [2025, 2024]  # newest first
    assert math.isnan(t.loc[2024, "Jan"])  # no month before
    assert t.loc[2024, "Feb"] == pytest.approx(1.0)  # 101 / 100 - 1
    assert t.loc[2025, "Jan"] == pytest.approx(100 * (112 / 111 - 1))  # vs. Dec 2024
    assert h["avg"]["Feb"] == pytest.approx((1.0 + 100 * (113 / 112 - 1)) / 2)
    assert h["counts"]["Jan"] == 1 and h["counts"]["Feb"] == 2
    assert h["partial"] is None  # 31 Dec 2025 is the last business day


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_table_level_and_partial_month():
    """Monthly table level and partial month."""
    df = _two_years()
    df = df[df["date"] <= "2025-12-15"]
    h = pl.monthly_table(df, 2024, 2025, "level")
    assert h["table"].loc[2024, "Mar"] == 102 and h["avg"] is None
    assert h["partial"] == (2025, 12)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_heatmap_years_at_least_five():
    """Heatmap years at least five."""
    assert pl.heatmap_years(date(2026, 10, 24), date(2026, 11, 24), 2000) == (2022, 2026)
    assert pl.heatmap_years(date(2016, 1, 1), date(2026, 11, 24), 2000) == (2016, 2026)
    assert pl.heatmap_years(None, date(2026, 11, 24), 2000) == (2000, 2026)
    assert pl.heatmap_years(None, date(2002, 1, 2), 2000) == (2000, 2002)


# ---------- cross-check ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _xc():
    """24 months of CC=F vs. IMF with known differences."""
    months = pd.date_range("2014-07-01", periods=24, freq="MS")
    diff = [5.0, -20.0] + [2.0, -4.0, 12.0, 1.0] * 5 + [3.0, -1.0]
    imf = [1000.0] * 24
    return pd.DataFrame({"month": months, "ccf_mean": [1000 * (1 + d / 100) for d in diff],
                         "imf": imf, "diff_pct": diff})


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_crosscheck_stats():
    """crosscheck_stats: mean difference, months within the band, largest and latest."""
    xc = _xc()
    period = pl.crosscheck_period(xc, date(2015, 6, 15), date(2016, 6, 30))
    s = pl.crosscheck_stats(xc, period)
    recent = xc[xc["month"] >= "2015-01-01"]["diff_pct"]
    assert s["months_since"] == len(recent) == 18
    assert s["mean_abs"] == pytest.approx(recent.abs().mean())
    assert s["within_band"] == int((recent.abs() <= 10).sum())
    assert s["largest"] == 12.0  # biggest absolute difference in the period, with sign
    assert s["latest"] == -1.0 and s["latest_month"] == date(2016, 6, 1)
    assert period["month"].iloc[0] == pd.Timestamp("2015-06-01")  # the whole start month


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_crosscheck_period_at_least_12_months_with_imf_values():
    """Crosscheck period at least 12 months with imf values."""
    xc = _xc()  # Jul 2014 to Jun 2016
    # A 1-month period at the end still shows the last 12 months with an IMF value.
    short = pl.crosscheck_period(xc, date(2016, 7, 24), date(2016, 8, 24))
    assert len(short) == 12 and short["month"].iloc[-1] == pd.Timestamp("2016-06-01")
    long = pl.crosscheck_period(xc, date(2014, 9, 10), date(2016, 8, 24))
    assert len(long) == 22 and long["month"].iloc[0] == pd.Timestamp("2014-09-01")
    assert len(pl.crosscheck_period(xc, None, date(2016, 8, 24))) == 24


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_crosscheck_in_chf_keeps_difference():
    """Crosscheck in chf keeps difference."""
    xc = _xc().iloc[:2]
    fx = pd.Series([0.9] * 62, index=pd.date_range("2014-07-01", periods=62, freq="D"))
    out = pl.crosscheck_in_currency(xc, fx, "CHF")
    assert out["imf"].iloc[0] == pytest.approx(900)
    assert list(out["diff_pct"]) == list(xc["diff_pct"])
    assert pl.crosscheck_in_currency(xc, fx, "USD") is xc


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_crosscheck_csv_columns():
    """The cross-check CSV has its columns with units."""
    text = pl.crosscheck_csv(_xc().iloc[:1], "USD").decode()
    assert text.splitlines()[0] == "Month,CC=F [USD/t],IMF [USD/t],Difference [%]"
    assert text.splitlines()[1] == "2014-07,1050.0,1000.0,5.0"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_crosscheck_stats_empty():
    """crosscheck_stats returns None without data."""
    assert pl.crosscheck_stats(_xc().iloc[0:0], _xc().iloc[0:0]) is None
