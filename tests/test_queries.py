"""Tests for the read functions (cocoa_risk/queries.py), step 7. Small made-up data, no internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import numpy as np
import pandas as pd
import pytest

from cocoa_risk import db, queries


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture
def filled_db(temp_db):
    """A tiny database: 3 years of prices, FX, weather, RONI, sugar."""
    days = pd.bdate_range("2024-01-01", "2026-11-20")
    prices = np.linspace(4000, 6000, len(days))
    db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "close": prices}), "prices")
    db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "series_id": "fx_chf_per_usd",
                            "value": 0.8}), "series_values")
    months = pd.date_range("2024-01-01", "2026-09-01", freq="MS")
    db.upsert(pd.DataFrame({"date": months.strftime("%Y-%m-%d"), "series_id": "imf_cocoa",
                            "value": 5000.0}), "series_values")
    db.upsert(pd.DataFrame({"date": months.strftime("%Y-%m-%d"), "series_id": "sugar",
                            "value": np.linspace(15, 20, len(months))}), "series_values")
    db.replace_all(pd.DataFrame({"month": months.strftime("%Y-%m-%d"), "season": "XXX",
                                 "roni": np.linspace(-1, 2, len(months))}), "enso")
    # Weather: 1991-2020 normal of 5 mm/day; the last 30 days only 2.5 mm/day in CIV.
    wdays = pd.date_range("2019-01-01", "2026-11-20")
    rain = np.where(wdays > pd.Timestamp("2026-10-21"), 2.5, 5.0)
    for point in ["civ_soubre", "gha_kumasi"]:
        db.upsert(pd.DataFrame({"date": wdays.strftime("%Y-%m-%d"), "point_id": point,
                                "precip_mm": rain if point.startswith("civ") else 5.0,
                                "temp_mean_c": 26.0, "soil_moisture": 0.3}), "weather_daily")
    db.log_update("cocoa_close", "ok", 1, "")
    return temp_db


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_in_chf_uses_the_exchange_rate(filled_db):
    """Price in chf uses the exchange rate."""
    usd = queries.price(currency="USD")
    chf = queries.price(currency="CHF")
    assert chf["close"].iloc[-1] == pytest.approx(usd["close"].iloc[-1] * 0.8)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_period_filter(filled_db):
    """price returns only the days of the chosen period."""
    df = queries.price(date(2026, 11, 1), date(2026, 11, 20))
    assert df["date"].min() >= pd.Timestamp("2026-11-01")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_cross_check_with_imf(filled_db):
    """Cross check with imf."""
    df = queries.price_vs_imf()
    assert {"month", "ccf_mean", "imf", "diff_pct"} <= set(df.columns)
    assert len(df) > 20


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_rain_anomaly_shows_dry_period(filled_db):
    """Rain anomaly shows dry period."""
    w = queries.weather("CIV", "rain")
    assert w["anomaly"].iloc[-1] == pytest.approx(-50, abs=1)  # half of normal rain
    both = queries.weather("both", "rain")
    assert both["anomaly"].iloc[-1] == pytest.approx(-25, abs=1)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_enso_has_phases(filled_db):
    """enso adds the phase to every month."""
    e = queries.enso()
    assert e["phase"].iloc[-1] == "El Niño" and e["phase"].iloc[0] == "La Niña"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_series_index_starts_at_100_and_skips_negative_series(filled_db):
    """Series index starts at 100 and skips negative series."""
    df = queries.series(("cocoa_close", "sugar", "roni"), date(2025, 1, 1), None, "index")
    assert df["cocoa_close"].iloc[0] == pytest.approx(100)
    assert df["sugar"].dropna().iloc[0] == pytest.approx(100)
    assert df.attrs["not_indexed"] == ["roni"]
    assert (pd.to_datetime(df["date"]).dt.day_of_week < 5).all()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_correlations_return_one_row_per_series(filled_db):
    """Correlations return one row per series."""
    c = queries.correlations(("cocoa_close", "sugar", "roni"))
    assert c["series_id"].tolist() == ["sugar", "roni"]
    assert c["months"].min() > 10


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_kpis(filled_db):
    """kpis returns price, 1-month change, rain, El Niño and exchange rate."""
    k = queries.kpis()
    assert k["price"] == pytest.approx(6000)
    assert k["change_1m_pct"] > 0
    assert k["rain_anomaly"]["CIV"] == pytest.approx(-50, abs=1)
    assert k["roni_phase"] == "El Niño"
    assert k["chf_per_usd"] == 0.8


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_overview_lists_every_catalog_series(filled_db):
    """Data overview lists every catalog series."""
    o = queries.data_overview()
    assert len(o) == 15
    row = o.set_index("series_id").loc["cocoa_close"]
    assert row["status"] == "ok" and row["rows"] > 700


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_freshness(filled_db):
    """freshness reports the last update and whether the data is stale."""
    f = queries.freshness()
    assert f["age_days"] == 0 and not f["is_stale"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_freshness_without_any_update(temp_db):
    """Freshness without any update."""
    assert queries.freshness()["is_stale"] is True


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchases_newest_first(filled_db):
    """purchases returns the newest purchase first."""
    db.add_purchase("2026-01-10", 10, 5000)
    db.add_purchase("2026-03-10", 20, 5200)
    assert queries.purchases()["quantity_t"].tolist() == [20, 10]


# ---------- Compare page (plan Compare 8.2) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_monthly_complete_months_and_rain_in_mm(filled_db):
    """Compare monthly complete months and rain in mm."""
    from cocoa_risk import config
    m = queries.compare_monthly()
    assert list(m.columns) == list(config.COMPARE_IDS)
    assert m.index[-1] == pd.Timestamp("2026-10-01")  # November is still running (C3)
    # October 2026 in CIV: 21 days of 5 mm and 10 days of 2.5 mm against a normal of 155 mm.
    assert m.loc["2026-10-01", "rain_CIV"] == pytest.approx(-25)
    assert m.loc["2026-10-01", "rain_GHA"] == pytest.approx(0)
    assert m.loc["2026-09-01", "sugar"] == pytest.approx(20)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_daily_rain_as_mm_vs_normal_on_weekdays(filled_db):
    """Compare daily rain as mm vs normal on weekdays."""
    wide = queries.compare_daily(("rain_CIV", "sugar"), date(2026, 10, 1), date(2026, 11, 20))
    assert list(wide.columns) == ["cocoa_close", "rain_CIV", "sugar"]
    assert (wide.index.day_of_week < 5).all()
    assert wide["rain_CIV"].iloc[-1] == pytest.approx(30 * 2.5 - 30 * 5)  # −75 mm


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_crosses_zero_matches_the_real_data():
    """Exactly the series listed in COMPARE_CROSSES_ZERO have values ≤ 0 (real database)."""
    from cocoa_risk import config
    m = queries.compare_monthly()
    if m.empty:
        pytest.skip("no data in data/cocoa.db")
    crosses = {c for c in m.columns if (m[c].dropna() <= 0).any()}
    assert crosses == set(config.COMPARE_CROSSES_ZERO)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_close_on_uses_the_last_trading_day(temp_db):
    """Close on uses the last trading day."""
    db.upsert(pd.DataFrame({"date": ["2026-11-19", "2026-11-20"], "close": [5300.0, 5400.0]}),
              "prices")
    assert queries.close_on(date(2026, 11, 21)) == (date(2026, 11, 20), 5400.0)  # Saturday
    assert queries.close_on(date(2026, 11, 19)) == (date(2026, 11, 19), 5300.0)
    assert queries.close_on(date(2026, 11, 1)) is None
