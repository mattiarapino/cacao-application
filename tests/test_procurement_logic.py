"""Unit tests of cocoa_risk/procurement_logic.py: small tables, values checked by hand (plan 8.1).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import numpy as np
import pandas as pd
import pytest

from cocoa_risk import procurement_logic as pl


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_cost_and_scenario() -> None:
    """cost and scenario: quantity x price x rate, and the cost after a change."""
    assert pl.cost(1_000, 5_000, 0.8) == pytest.approx(4_000_000)
    sc = pl.scenario(1_000, 5_000, 0.8, 20)
    assert sc["today"] == pytest.approx(4.0e6)
    assert sc["scenario"] == pytest.approx(4.8e6)
    assert sc["diff"] == pytest.approx(0.8e6)
    assert pl.scenario(0, 5_000, 0.8, 20)["diff"] == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_historical_moves() -> None:
    """historical_moves gives all past moves of one horizon in %."""
    moves = pl.historical_moves(pd.Series([100.0, 110.0, 121.0]), 1)
    assert list(moves.round(6)) == [10.0, 10.0]
    assert pl.historical_moves(pd.Series([100.0, 110.0]), 5).empty


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_move_stats_share_and_words_at_the_limits() -> None:
    """Move stats share and words at the limits."""
    moves = pd.Series(np.arange(-49, 51, dtype=float))  # −49 … +50, 100 values
    s = pl.move_stats(moves, 20)
    assert s["n"] == 100
    assert s["share"] == pytest.approx(31.0)  # 20 … 50
    assert s["p5"] == pytest.approx(np.percentile(moves, 5))
    assert s["p95"] == pytest.approx(np.percentile(moves, 95))
    assert pl.move_stats(moves, -40)["share"] == pytest.approx(10.0)  # −49 … −40
    assert pl.move_stats(moves, 0)["share"] is None
    assert (pl.move_word(4.9), pl.move_word(5), pl.move_word(19.9), pl.move_word(20)) == \
        ("extreme", "uncommon", "uncommon", "common")
    assert pl.move_stats(pd.Series(dtype=float), 20)["n"] == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_histogram_edge_classes_and_total() -> None:
    """Histogram edge classes and total."""
    h = pl.histogram(pd.Series([-70.0, -3.0, 0.0, 2.0, 160.0]))
    assert h["share"].sum() == pytest.approx(100)
    assert h.iloc[0]["share"] == pytest.approx(20) and h.iloc[-1]["share"] == pytest.approx(20)
    assert h.loc[h["left"] == 0, "share"].item() == pytest.approx(40)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fx_grid_centre_and_corner() -> None:
    """Fx grid centre and corner."""
    g = pl.fx_grid(1_000, 5_000, 0.8)
    assert g.loc[0, 0] == pytest.approx(4.0)
    assert g.loc[10, 40] == pytest.approx(1.4 * 1.1 * 4.0)
    assert list(g.index) == [10, 5, 0, -5, -10]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_strategy_replay_by_hand() -> None:
    """Strategy replay by hand."""
    m = pd.Series([100.0, 100.0, 200.0, 200.0],
                  index=pd.date_range("2020-01-01", periods=4, freq="MS"))
    r = pl.strategy_replay(m, 2)
    # Start months 1-3: spread = 0 %, +50 %, 0 %; wait = 0 %, +100 %, 0 %.
    assert r["spread"]["n"] == 3
    assert r["spread"]["worst"] == pytest.approx(50) and r["spread"]["best"] == 0
    assert r["wait"]["worst"] == pytest.approx(100)
    assert r["spread"]["median"] == 0 and r["wait"]["median"] == 0
    assert r["today"]["worst"] == 0 and r["today"]["p95"] == 0
    assert pl.strategy_replay(m, 5)["wait"]["n"] == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_monthly_means_drop_the_running_month() -> None:
    """Monthly means drop the running month."""
    days = pd.bdate_range("2026-01-01", "2026-03-10")
    prices = pd.DataFrame({"date": days, "close": 1.0})
    m = pl.monthly_means(prices)
    assert list(m.index.month) == [1, 2]
    full = prices[prices["date"] <= "2026-02-27"]  # last business day of February
    assert list(pl.monthly_means(full).index.month) == [1, 2]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_validate_purchase_messages() -> None:
    """validate_purchase returns one clear message per wrong field."""
    today = date(2026, 11, 26)
    ok = pl.validate_purchase(date(2026, 11, 2), 1_000, 5_000, "Easter", today)
    assert ok == []
    assert pl.validate_purchase(date(2026, 11, 2), 1_000, None, "", today) == []
    cases = [(date(2026, 12, 1), 1, 1, ""), (date(1999, 12, 31), 1, 1, ""),
             (date(2026, 11, 2), 0, 1, ""), (date(2026, 11, 2), -5, 1, ""),
             (date(2026, 11, 2), 1, 0, ""), (date(2026, 11, 2), 1, 1, "x" * 121),
             (None, 1, 1, "")]
    for day, q, p, note in cases:
        assert len(pl.validate_purchase(day, q, p, note, today)) == 1


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchase_table_and_totals() -> None:
    """Purchase table and totals."""
    buys = pd.DataFrame({"id": [1, 2], "purchase_date": ["2026-03-02", "2026-06-01"],
                         "quantity_t": [2_000.0, 1_000.0], "price_usd_t": [8_000.0, 5_000.0],
                         "note": ["a", None]})
    fx = pd.Series([0.9, 0.8], index=pd.to_datetime(["2026-03-01", "2026-05-29"]))
    usd = pl.purchase_table(buys, fx, 6_000, 0.85, "USD")
    assert pl.purchase_totals(usd)["average_usd"] == pytest.approx(7_000)
    assert usd["paid_vs_today"].tolist() == pytest.approx([4_000_000, -1_000_000])
    chf = pl.purchase_table(buys, fx, 6_000, 0.85, "CHF")
    assert chf["cost"].tolist() == pytest.approx([2_000 * 8_000 * 0.9, 1_000 * 5_000 * 0.8])
    assert chf["paid_vs_today"].iloc[1] == pytest.approx(4_000_000 - 1_000 * 6_000 * 0.85)
    assert chf["note"].tolist() == ["a", ""]
    assert pl.purchase_table(buys.iloc[:0], fx, 6_000, 0.85, "USD").empty
    assert pl.purchase_totals(usd.iloc[:0])["count"] == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_market_context_without_data_gives_dashes() -> None:
    """Market context without data gives dashes."""
    prices = pd.DataFrame({"date": pd.to_datetime(["2026-01-02", "2026-02-02"]),
                           "close": [100.0, 110.0]})
    empty = pd.DataFrame(columns=["date", "anomaly"])
    out = pl.market_context(pd.Series(["2026-02-02"]), prices, empty,
                            pd.DataFrame(columns=["month", "roni"]))
    assert out == ["Price +10 % in 30 d · Rain CI – · El Niño –"]
    assert pl.market_context(pd.Series(["2001-01-01"]), prices, empty,
                             pd.DataFrame(columns=["month", "roni"]))[0].startswith("Price –")
