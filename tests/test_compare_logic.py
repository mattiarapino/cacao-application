"""Unit tests for cocoa_risk/compare_logic.py: every number of the Compare page, checked by hand.

Small example tables with values that can be recalculated on paper (plan Compare 8.1).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import numpy as np
import pandas as pd
import pytest

from cocoa_risk import compare_logic as cl

CZ = ("rain", "roni")
CAT = ("coffee", "sugar", "brent", "palm")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _monthly(n=36, **cols):
    """Made-up monthly table: one column per keyword, n months from Jan 2020."""
    idx = pd.date_range("2020-01-01", periods=n, freq="MS")
    return pd.DataFrame({k: list(v) for k, v in cols.items()}, index=idx)


# ---------- apply_pick / remove ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_apply_pick_adds_up_to_three_then_warns():
    """Apply pick adds up to three then warns."""
    chosen, slots, warn = cl.apply_pick([], {}, ["coffee"], CAT)
    assert chosen == ["coffee"] and slots == {"coffee": 0} and not warn
    chosen, slots, _ = cl.apply_pick(chosen, slots, ["coffee", "sugar", "brent"], CAT)
    assert chosen == ["coffee", "sugar", "brent"] and slots == {"coffee": 0, "sugar": 1, "brent": 2}
    again, same, warn = cl.apply_pick(chosen, slots, ["coffee", "sugar", "brent", "palm"], CAT)
    assert warn and again == chosen and same == slots


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_removed_series_frees_its_place_and_the_others_keep_theirs():
    """Removed series frees its place and the others keep theirs."""
    chosen, slots = cl.remove(["coffee", "sugar", "brent"], {"coffee": 0, "sugar": 1, "brent": 2},
                              "coffee")
    assert chosen == ["sugar", "brent"] and slots == {"sugar": 1, "brent": 2}
    chosen, slots, warn = cl.apply_pick(chosen, slots, ["sugar", "brent", "palm"], CAT)
    assert slots["palm"] == 0 and slots["sugar"] == 1 and not warn  # the free place, not a new one


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_unpicking_in_a_category_removes_only_that_series():
    """Unpicking in a category removes only that series."""
    chosen, slots, warn = cl.apply_pick(["coffee", "rain"], {"coffee": 0, "rain": 1}, [], CAT)
    assert chosen == ["rain"] and slots == {"rain": 1} and not warn


# ---------- index_to_100 / legend / export ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_index_to_100_uses_first_valid_value_and_keeps_zero_series_absolute():
    """Index to 100 uses first valid value and keeps zero series absolute."""
    wide = pd.DataFrame({"a": [np.nan, 50.0, 75.0], "rain": [-5.0, 3.0, 1.0]},
                        index=pd.date_range("2025-01-01", periods=3))
    out = cl.index_to_100(wide, CZ)
    assert np.isnan(out["a"].iloc[0]) and out["a"].iloc[1] == 100 and out["a"].iloc[2] == 150
    assert list(out["rain"]) == [-5.0, 3.0, 1.0]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_legend_values_change_in_period_or_latest_value():
    """Legend values change in period or latest value."""
    wide = pd.DataFrame({"cocoa_close": [2000.0, 4260.0], "rain": [3.0, -12.5]},
                        index=pd.date_range("2025-01-01", periods=2))
    units = {"cocoa_close": "USD/t", "rain": "mm vs. normal"}
    v = cl.legend_values(wide, ["cocoa_close", "rain"], "index", CZ, units)
    assert v["cocoa_close"] == ("+113 %", "in period")
    assert v["rain"] == ("−12.50 mm vs. normal", "latest")
    v = cl.legend_values(wide, ["cocoa_close"], "absolute", CZ, units)
    assert v["cocoa_close"] == ("4,260 USD/t", "latest")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_table_columns_with_units_and_index_base():
    """Export table columns with units and index base."""
    wide = pd.DataFrame({"cocoa_close": [100.0, 110.0], "rain": [1.0, 2.0]},
                        index=pd.date_range("2021-11-26", periods=2))
    t = cl.export_table(wide, ["cocoa_close", "rain"],
                        {"cocoa_close": "Cocoa futures [USD/t]", "rain": "Rain [mm vs. normal]"},
                        indexed=["cocoa_close"], base_text="26 Nov 2021 = 100")
    assert list(t.columns) == ["Date", "Cocoa futures [index, 26 Nov 2021 = 100]",
                               "Rain [mm vs. normal]"]
    assert t["Date"].iloc[0] == "2021-11-26"


# ---------- changes and correlation ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_changes_percent_for_positive_and_difference_for_zero_series():
    """Changes percent for positive and difference for zero series."""
    m = _monthly(3, cocoa_close=[100, 120, 90], rain=[-5, 5, 2])
    c = cl.changes(m, CZ)
    assert c["cocoa_close"].iloc[1] == pytest.approx(20) and c["cocoa_close"].iloc[2] == pytest.approx(-25)
    assert c["rain"].iloc[1] == 10 and c["rain"].iloc[2] == -3


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_correlation_plus_one_minus_one_and_near_zero():
    """Correlation plus one minus one and near zero."""
    rng = np.random.default_rng(1)
    cocoa = 100 * np.cumprod(1 + rng.normal(0, 0.05, 60))
    same = cocoa * 2
    opposite = 100 * np.cumprod(1 - np.r_[0, np.diff(cocoa) / cocoa[:-1]])
    noise = 100 * np.cumprod(1 + np.random.default_rng(99).normal(0, 0.05, 60))
    m = _monthly(60, cocoa_close=cocoa, same=same, opposite=opposite, noise=noise)
    rows = cl.correlations_with_cocoa(m, None, None, "changes", CZ).set_index("series_id")
    assert rows.loc["same", "r"] == pytest.approx(1)
    assert rows.loc["opposite", "r"] == pytest.approx(-1)
    assert abs(rows.loc["noise", "r"]) < 0.3
    assert rows.loc["same", "months"] == 59 and not rows["uncertain"].any()
    assert list(rows.index) == ["same", "noise", "opposite"]  # sorted by r


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_correlation_window_short_series_and_missing_series():
    """Correlation window short series and missing series."""
    m = _monthly(36, cocoa_close=np.arange(1, 37) ** 1.5, short=[np.nan] * 26 + list(range(1, 11)),
                 empty=[np.nan] * 36)
    rows = cl.correlations_with_cocoa(m, date(2020, 1, 1), date(2022, 12, 1), "changes", CZ)
    assert set(rows["series_id"]) == {"short"}  # no common months: left out
    assert rows.iloc[0]["months"] == 9 and rows.iloc[0]["uncertain"]
    one_year = cl.correlations_with_cocoa(
        _monthly(36, cocoa_close=np.arange(1, 37) ** 1.5, a=np.arange(1, 37) ** 1.2),
        date(2022, 1, 1), date(2022, 12, 1), "changes", CZ)
    assert one_year.iloc[0]["months"] == 12


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_strongest_pair_finds_the_built_pair_without_cocoa():
    """Strongest pair finds the built pair without cocoa."""
    rng = np.random.default_rng(3)
    a = 100 * np.cumprod(1 + rng.normal(0, 0.03, 40))
    m = _monthly(40, cocoa_close=a * 3, a=a, b=a * 1.5,
                 c=100 * np.cumprod(1 + rng.normal(0, 0.03, 40)))
    pair = cl.strongest_pair(m, None, None, CZ)
    assert set(pair[:2]) == {"a", "b"} and pair[2] == pytest.approx(1)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("r,word", [(0.19, "no meaningful link"), (-0.2, "a weak link"),
                                    (0.39, "a weak link"), (0.4, "a moderate link"),
                                    (-0.6, "a strong link")])
def test_strength_word_bounds(r, word):
    """strength_word picks the right word at each |r| threshold."""
    assert cl.strength_word(r) == word


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_verdict_counts_and_strongest():
    """Verdict counts and strongest."""
    rows = pd.DataFrame({"series_id": ["a", "b", "c"], "r": [0.31, 0.05, -0.62],
                         "months": 59, "uncertain": False})
    v = cl.verdict(rows, "changes")
    assert v["count"] == 1 and v["total"] == 3 and v["strongest"] == "c"
    assert cl.verdict(rows, "levels")["count"] == 1


# ---------- episodes ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_episode_changes_cocoa_first_zero_series_and_missing():
    """Episode changes cocoa first zero series and missing."""
    m = _monthly(3, cocoa_close=[100, 200, 420], coffee=[100, 120, 150], brent=[80, 70, 60],
                 rain=[-3, 2, 4], cftc=[np.nan, 1, 2])
    table, zero, missing = cl.episode_changes(m, m.index[0], m.index[2], CZ)
    assert list(table["series_id"]) == ["cocoa_close", "coffee", "brent"]
    assert table["change_pct"].iloc[0] == pytest.approx(320)
    assert table["change_pct"].iloc[2] == pytest.approx(-25)
    assert zero.iloc[0].to_dict() == {"series_id": "rain", "start": -3.0, "end": 4.0}
    assert missing == ["cftc"]


# ---------- lag and rolling correlation ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_lag_three_months_finds_the_built_effect():
    """Lag three months finds the built effect."""
    rng = np.random.default_rng(5)
    x = rng.normal(0, 1, 60)
    y = np.r_[rng.normal(0, 1, 3), x[:-3]]  # cocoa follows x three months later
    idx = pd.date_range("2018-01-01", periods=60, freq="MS")
    chg = pd.DataFrame({"cocoa_close": y, "x": x}, index=idx)
    pairs = cl.lagged_pairs(chg, "x", 3, None, None)
    assert pairs["x"].corr(pairs["y"]) == pytest.approx(1)
    assert len(pairs) == 57
    assert abs(cl.lagged_pairs(chg, "x", 0, None, None).corr().iloc[0, 1]) < 0.5


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_rolling_corr_needs_18_months():
    """Rolling corr needs 18 months."""
    idx = pd.date_range("2018-01-01", periods=30, freq="MS")
    v = np.sin(np.arange(30))
    chg = pd.DataFrame({"cocoa_close": v, "x": v}, index=idx)
    roll = cl.rolling_corr(chg, "x", 0)
    assert roll.index[0] == idx[17] and roll.iloc[-1] == pytest.approx(1)
    assert cl.rolling_corr(chg.iloc[:17], "x", 0).empty


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_detail_sentence_and_signs():
    """Detail sentence and signs."""
    text = cl.detail_sentence("El Niño index (RONI)", 0.21, 57, 3, "the last 5 years")
    assert text.startswith("Over the last 5 years, El Niño index (RONI) (3 months earlier) and "
                           "cocoa show a weak link: r = +0.21 over 57 months.")
    assert "go up as well" in text
    assert "(1 month earlier)" in cl.detail_sentence("A", -0.5, 30, 1, "x")
    assert "tended to go down" in cl.detail_sentence("A", -0.5, 30, 1, "x")
    assert "does not help" in cl.detail_sentence("A", -0.001, 30, 0, "x")
    assert "r = 0.00" in cl.detail_sentence("A", -0.001, 30, 0, "x")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fit_line():
    """fit_line returns slope and intercept of a perfect line, None if all x are equal."""
    slope, intercept = cl.fit_line(pd.Series([0.0, 1, 2]), pd.Series([1.0, 3, 5]))
    assert slope == pytest.approx(2) and intercept == pytest.approx(1)
    assert cl.fit_line(pd.Series([1.0, 1, 1]), pd.Series([1.0, 2, 3])) is None
