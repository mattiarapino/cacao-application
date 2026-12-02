"""Unit tests for cocoa_risk/supply_logic.py: every number of the Supply page, checked by hand.

Small example series with values that can be recalculated on paper (plan Supply 8.1).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import numpy as np
import pandas as pd
import pytest

from cocoa_risk import facts
from cocoa_risk import supply_logic as sl


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _daily(start: str, end: str, value) -> pd.Series:
    """Daily series; `value` is a number or a function of the dates."""
    days = pd.date_range(start, end, freq="D")
    values = value(days) if callable(value) else [float(value)] * len(days)
    return pd.Series(values, index=days, dtype=float)


# ---------- anomaly and label ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_anomaly_rain_in_percent_and_temperature_in_degrees():
    """Anomaly rain in percent and temperature in degrees."""
    assert sl.anomaly(50, 100, "rain") == pytest.approx(-50)
    assert sl.anomaly(27.4, 26.9, "temperature") == pytest.approx(0.5)
    assert np.isnan(sl.anomaly(10, 0, "rain"))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("value,variable,word", [
    (-10, "rain", "Drier"), (-9.9, "rain", "Normal"), (9.9, "rain", "Normal"), (10, "rain", "Wetter"),
    (0.5, "temperature", "Warmer"), (0.4, "temperature", "Normal"), (-0.5, "temperature", "Cooler")])
def test_label_thresholds(value, variable, word):
    """label gives the right word (dry, wet, ...) at each threshold."""
    assert sl.label(value, variable) == word


# ---------- monthly_anomaly ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_anomaly_half_the_rain_is_minus_50_percent():
    """Monthly anomaly half the rain is minus 50 percent."""
    norm = _daily("1991-01-01", "2020-12-31", 2.0)
    now = _daily("2025-01-01", "2025-01-31", 1.0)
    m = sl.monthly_anomaly(pd.concat([norm, now]), "rain").set_index("month")
    row = m.loc[pd.Timestamp("2025-01-01")]
    assert row["value"] == pytest.approx(31) and row["norm"] == pytest.approx(62)
    assert row["anomaly"] == pytest.approx(-50) and not row["partial"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_anomaly_running_month_uses_the_normal_up_to_the_same_day():
    """Monthly anomaly running month uses the normal up to the same day."""
    norm = _daily("1991-01-01", "2020-12-31", 2.0)
    now = _daily("2025-03-01", "2025-03-10", 2.0)  # 10 of 31 days, exactly normal
    m = sl.monthly_anomaly(pd.concat([norm, now]), "rain")
    last = m.iloc[-1]
    assert last["partial"] and last["days"] == 10
    assert last["norm"] == pytest.approx(20) and last["anomaly"] == pytest.approx(0)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_anomaly_temperature_is_a_mean():
    """Monthly anomaly temperature is a mean."""
    norm = _daily("1991-01-01", "2020-12-31", 26.0)
    now = _daily("2025-01-01", "2025-01-31", 27.5)
    m = sl.monthly_anomaly(pd.concat([norm, now]), "temperature")
    assert m.iloc[-1]["anomaly"] == pytest.approx(1.5)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_heatmap_table_has_all_years_and_months():
    """Heatmap table has all years and months."""
    norm = _daily("1991-01-01", "2020-12-31", 2.0)
    now = _daily("2024-01-01", "2024-02-29", 1.0)
    table = sl.heatmap_table(sl.monthly_anomaly(pd.concat([norm, now]), "rain"), 2023, 2024)
    assert list(table.index) == [2023, 2024] and list(table.columns) == list(sl.MONTHS)
    assert table.loc[2024, "Jan"] == pytest.approx(-50) and table.loc[2023].isna().all()


# ---------- season_profile and normal_band ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_season_profile_is_a_running_total_without_29_february():
    """Season profile is a running total without 29 february."""
    s = sl.season_profile(_daily("2024-01-01", "2024-12-31", 1.0), "rain", 2024)
    assert len(s) == 365 and s.index[0] == 1 and s.index[-1] == 365
    assert s.iloc[-1] == pytest.approx(365)  # 366 days of 1 mm, 29 Feb left out
    assert s.loc[60] == pytest.approx(60)  # 1 March is day 60 in every year


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_season_profile_temperature_is_a_7_day_mean():
    """Season profile temperature is a 7 day mean."""
    s = sl.season_profile(_daily("2025-01-01", "2025-01-14", lambda d: d.day.astype(float)),
                          "temperature", 2025)
    assert s.loc[7] == pytest.approx(4.0)  # mean of 1 … 7


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_normal_band_is_p10_and_p90_over_1991_to_2020():
    """Normal band is p10 and p90 over 1991 to 2020."""
    s = _daily("1991-01-01", "2020-12-31", lambda d: (d.year - 1990).astype(float))  # 1 … 30
    band = sl.normal_band(s, "temperature")
    assert band.loc[100, "mean"] == pytest.approx(15.5)
    assert band.loc[100, "low"] == pytest.approx(np.percentile(range(1, 31), 10))
    assert band.loc[100, "high"] == pytest.approx(np.percentile(range(1, 31), 90))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_day_to_date():
    """day_to_date turns a day of the year into a date for the chart axis."""
    assert sl.day_to_date(60) == pd.Timestamp("2001-03-01")


# ---------- points_last30 and the sentence ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_points_last30_60_against_40_mm_is_plus_50_percent():
    """Points last30 60 against 40 mm is plus 50 percent."""
    days = pd.date_range("1991-01-01", "2025-06-30", freq="D")
    rain = np.where(days.year >= 2025, 2.0, 4 / 3)  # 30 days: 60 mm now, 40 mm normal
    daily = pd.DataFrame({"point_id": "p1", "date": days, "precip_mm": rain, "temp_mean_c": 26.0})
    points = pd.DataFrame([{"point_id": "p1", "name": "Daloa", "country": "CIV",
                            "lat": 6.9, "lon": -6.4}])
    out = sl.points_last30(daily, points).iloc[0]
    assert out["rain_mm"] == pytest.approx(60) and out["rain_norm"] == pytest.approx(40)
    assert out["rain_pct"] == pytest.approx(50) and out["temp_diff"] == pytest.approx(0)
    assert out["last_date"] == date(2025, 6, 30)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_conditions_sentence_names_the_driest_point():
    """Conditions sentence names the driest point."""
    points = pd.DataFrame({"name": ["A", "B", "C"], "rain_mm": [30, 80, 100],
                           "rain_norm": [60, 100, 90], "rain_pct": [-50, -20, 11.1]})
    text = sl.conditions_sentence(points, 0.62, "El Niño")
    assert text.startswith("2 of 3 locations got less rain")
    assert "Driest: A with 30 mm instead of 60 mm (−50 %)" in text
    assert "+0.62 (El Niño)" in text
    assert sl.conditions_sentence(points.iloc[0:0], None, None) == ""


# ---------- fixed ICCO figures ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_share_and_harvest_change_from_icco_tonnes():
    """Share and harvest change from icco tonnes."""
    s = sl.share("2022/23")
    assert round(s["both"], 1) == 57.7 and round(s["civ"], 1) == 44.7
    assert round(s["gha"], 1) == 13.0 and round(s["rest"], 1) == 42.3
    assert s["civ"] + s["gha"] + s["rest"] == pytest.approx(100)
    assert round(sl.harvest_change(), 1) == -26.7
    assert facts.HARVEST_DROP_CIV_GHA.text == f"{abs(round(sl.harvest_change())):.0f} %"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_period_start_all_is_2000():
    """Period start all is 2000."""
    assert sl.period_start("ALL", date(2026, 11, 20)) == date(2000, 1, 1)
    assert sl.period_start("1Y", date(2026, 11, 20)).year == 2025


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_enso_phases_join_consecutive_months():
    """Enso phases join consecutive months."""
    months = pd.date_range("2023-04-01", periods=6, freq="MS")
    enso = pd.DataFrame({"month": months, "phase": ["Neutral", "El Niño", "El Niño", "Neutral",
                                                    "La Niña", "La Niña"]})
    runs = sl.enso_phases(enso)
    assert runs == [(pd.Timestamp("2023-05-01"), pd.Timestamp("2023-06-30"), "El Niño"),
                    (pd.Timestamp("2023-08-01"), pd.Timestamp("2023-09-30"), "La Niña")]
