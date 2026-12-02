"""Tests for the Open-Meteo loader (cocoa_risk/sources/open_meteo.py), step 4. Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

from cocoa_risk import config, db
from cocoa_risk.sources import open_meteo


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def location(rain, temp=None, soil=None):
    """One location in the shape of an Open-Meteo answer (3 days)."""
    n = len(rain)
    return {"daily": {
        "time": ["2026-11-20", "2026-11-21", "2026-11-22"][:n],
        "precipitation_sum": rain,
        "temperature_2m_mean": temp or [26.0] * n,
        "soil_moisture_0_to_7cm_mean": soil or [0.3] * n,
    }}


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_parse_assigns_points_in_request_order_and_drops_empty_days():
    """Parse assigns points in request order and drops empty days."""
    answer = [location([1.0, 2.0, None], [26.0, 27.0, None], [0.3, 0.3, None]),
              location([0.0, 5.0, None], [25.0, 25.0, None], [0.2, 0.2, None])]
    df = open_meteo.parse(answer, ["civ_soubre", "gha_kumasi"])
    assert len(df) == 4  # the empty last day is dropped for both points
    assert df[df.point_id == "gha_kumasi"]["precip_mm"].tolist() == [0.0, 5.0]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_blocks_split_long_periods():
    """Blocks split long periods."""
    blocks = open_meteo._blocks(date(1991, 1, 1), date(2026, 11, 24))
    assert blocks[0] == (date(1991, 1, 1), date(2000, 12, 31))
    assert blocks[-1][1] == date(2026, 11, 24)
    assert all(b[0] <= b[1] for b in blocks)
    # Blocks follow each other without gaps.
    assert all((blocks[i + 1][0] - blocks[i][1]).days == 1 for i in range(len(blocks) - 1))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_short_period_is_one_block():
    """Short period is one block."""
    assert open_meteo._blocks(date(2026, 11, 1), date(2026, 11, 24)) == [
        (date(2026, 11, 1), date(2026, 11, 24))]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fetch_sends_all_points_in_one_request(monkeypatch, temp_db):
    """Fetch sends all points in one request."""
    calls = []

    class Fake:
        """Stand-in for the Open-Meteo response."""
        def json(self):
            """Return the fixture JSON like requests would."""
            return [location([1.0, 2.0, 3.0]) for _ in config.WEATHER_POINTS]

    monkeypatch.setattr(open_meteo.http, "get", lambda url, params=None: calls.append(params) or Fake())
    df = open_meteo.fetch(date(2026, 11, 20), date(2026, 11, 22))
    assert len(calls) == 1
    assert calls[0]["latitude"].count(",") == 5  # 6 locations
    assert db.upsert(df, "weather_daily") == 18
