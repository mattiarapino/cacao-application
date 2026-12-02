"""Tests of the own model (cocoa_risk/model_logic.py): no look-ahead, reproducible, honest test.

Synthetic data keep the tests fast; one test trains on the real database once.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cocoa_risk import config
from cocoa_risk import model_logic as ml


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _inputs(years: int = 8, seed: int = 0) -> ml.Inputs:
    """Random but realistic data: price with changing volatility, rain, RONI, CFTC, FX, GSCPI."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2009-01-01", periods=252 * years)
    vol = 0.01 + 0.01 * (np.sin(np.arange(len(days)) / 90) + 1)  # calm and rough phases
    close = 3000 * np.exp(np.cumsum(rng.normal(0, vol)))
    prices = pd.DataFrame({"date": days, "close": close, "is_roll_jump": 0})
    cal = pd.date_range("1991-01-01", days[-1], freq="D")
    rain = pd.concat([pd.DataFrame({"date": cal, "country": c,
                                    "precip_mm": rng.gamma(1.0, 4.0, len(cal))})
                      for c in ("CIV", "GHA")])
    months = pd.date_range("1991-01-01", days[-1], freq="MS")
    enso = pd.DataFrame({"month": months, "roni": rng.normal(0, 1, len(months))})
    weeks = pd.date_range("2009-01-06", days[-1], freq="W-TUE")
    return ml.Inputs(prices=prices, rain=rain, enso=enso,
                     cftc=pd.Series(rng.normal(0, 20000, len(weeks)), index=weeks),
                     fx=pd.Series(0.9 + rng.normal(0, 0.01, len(days)).cumsum() / 10, index=days),
                     gscpi=pd.Series(rng.normal(0, 1, len(months)), index=months))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_published_respects_the_lag() -> None:
    """Published respects the lag."""
    idx = pd.date_range("2024-01-01", "2024-01-20", freq="D")
    s = pd.Series([1.0, 2.0], index=pd.to_datetime(["2024-01-02", "2024-01-09"]))
    out = ml.published(s, idx, lag_days=4)
    assert out.loc["2024-01-05"] != out.loc["2024-01-05"]  # NaN: not yet published
    assert out.loc["2024-01-06"] == 1.0 and out.loc["2024-01-12"] == 1.0
    assert out.loc["2024-01-13"] == 2.0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_values_wait_for_their_release() -> None:
    """Monthly values wait for their release."""
    idx = pd.date_range("2024-01-01", "2024-04-30", freq="D")
    roni = pd.Series([0.5], index=pd.to_datetime(["2024-01-01"]))  # season DJF, centre January
    out = ml.published(roni, idx, ml.PUBLICATION_LAG_DAYS["roni"], lag_months=2)
    assert out.loc[:"2024-03-10"].isna().all()
    assert out.loc["2024-03-11"] == 0.5


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_features_do_not_change_when_the_future_changes() -> None:
    """Look-ahead check: changing data after a day must not change that day's features."""
    inp = _inputs()
    X, _ = ml.build_features(inp)
    cut = X.index[len(X) // 2]
    future = inp.prices["date"] > cut
    shocked = ml.Inputs(**{**inp.__dict__, "prices": inp.prices.assign(
        close=np.where(future, inp.prices["close"] * 3, inp.prices["close"]))})
    X2, _ = ml.build_features(shocked)
    pd.testing.assert_frame_equal(X.loc[:cut], X2.loc[:cut])


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_target_is_the_future_volatility() -> None:
    """Target is the future volatility."""
    X, y = ml.build_features(_inputs())
    assert y.iloc[-ml.HORIZON:].isna().all()           # still unknown at the end
    assert y.dropna().gt(0).all()
    assert list(X.columns) == list(ml.FEATURES)
    assert X.index[0] >= pd.Timestamp(ml.TRAIN_START)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_walk_forward_trains_only_on_the_past() -> None:
    """Walk forward trains only on the past."""
    X, y = ml.build_features(_inputs())
    pred, imp = ml.walk_forward(X, y, first_year=2013)
    assert pred.index.min().year == 2013
    assert set(pred.columns) == {"actual", *ml.MODELS}
    assert imp.sum() == pytest.approx(100)
    assert (imp >= 0).all()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_results_are_reproducible() -> None:
    """Two runs of the model with the same seed give the same forecast."""
    X, y = ml.build_features(_inputs())
    a, _ = ml.walk_forward(X, y, first_year=2015, importance=False)
    b, _ = ml.walk_forward(X, y, first_year=2015, importance=False)
    pd.testing.assert_frame_equal(a, b)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_metrics_and_levels() -> None:
    """Error measures and risk levels are calculated as documented."""
    pred = pd.DataFrame({"actual": [0.2, 0.4], "rf": [0.2, 0.3], "linear": [0.1, 0.4],
                         "naive20": [0.3, 0.3], "naive60": [0.2, 0.4]})
    m = ml.metrics(pred)
    assert m.loc["naive60", "mape"] == 0
    assert m.loc["rf", "mape"] == pytest.approx(12.5)
    assert m.loc["rf", "win_vs_naive20"] == 50
    hist = pd.Series(range(1, 10), dtype=float)
    assert [ml.risk_level(v, hist) for v in (1, 5, 9)] == ["Low", "Normal", "High"]
    assert ml.swing_from_vol(0.4) == pytest.approx(0.4 * np.sqrt(20 / 252) * 100)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_roll_jumps_are_removed_from_returns() -> None:
    """Roll jumps are removed from returns."""
    p = pd.DataFrame({"date": pd.bdate_range("2024-01-01", periods=3),
                      "close": [100.0, 150.0, 150.0], "is_roll_jump": [0, 1, 0]})
    lp, ret = ml.adjusted_log_price(p)
    assert ret.iloc[1] == 0 and lp.iloc[-1] == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.skipif(not (config.BASE_DIR / "data" / "cocoa.db").exists(), reason="no database")
def test_model_on_real_data_beats_the_naive_rule() -> None:
    """The model on the shipped database: valid forecast, honest test, all sources used."""
    from cocoa_risk import queries
    r = queries.model_results()
    assert r and 0 < r["swing"] < 100 and r["level"] in ml.LEVELS
    assert r["trained_until"] < r["as_of"]
    m = r["metrics"]
    assert m.loc["rf", "mape"] < m.loc["naive20", "mape"]
    assert r["pred"].index.min().year == ml.FIRST_TEST_YEAR
