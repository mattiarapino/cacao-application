"""Tests for the FRED loader (cocoa_risk/sources/fred.py), step 2. Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

from cocoa_risk import catalog, db
from cocoa_risk.sources import fred

# Shape of a real FRED answer (checked on 24.11.2026); "." marks a holiday.
SAMPLE = """observation_date,DEXSZUS
2026-11-19,0.8401
2026-11-20,0.8377
2026-11-21,.
2026-11-24,0.8350
"""


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
class FakeResponse:
    """Stands in for requests.Response in tests."""

    def __init__(self, text: str):
        """Keep the CSV text the fake response returns."""
        self.text = text


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_parse_drops_missing_values_and_formats_dates():
    """Parse drops missing values and formats dates."""
    df = fred.parse_csv(SAMPLE, "fx_chf_per_usd")
    assert list(df.columns) == ["date", "series_id", "value"]
    assert df["date"].tolist() == ["2026-11-19", "2026-11-20", "2026-11-24"]
    assert df["value"].tolist() == [0.8401, 0.8377, 0.8350]
    assert (df["series_id"] == "fx_chf_per_usd").all()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fetch_asks_for_the_right_series_and_filters_the_period(monkeypatch):
    """Fetch asks for the right series and filters the period."""
    calls = {}

    def fake_get(url, params=None):
        """Return the fixture CSV instead of calling FRED."""
        calls["url"], calls["params"] = url, params
        return FakeResponse(SAMPLE)

    monkeypatch.setattr(fred.http, "get", fake_get)
    series = catalog.SERIES_BY_ID["fx_chf_per_usd"]
    df = fred.fetch(series, date(2026, 11, 20), date(2026, 11, 30))
    assert calls["params"]["id"] == "DEXSZUS"
    assert df["date"].tolist() == ["2026-11-20", "2026-11-24"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fred_rows_fit_into_the_database(temp_db):
    """Fred rows fit into the database."""
    df = fred.parse_csv(SAMPLE, "fx_chf_per_usd")
    assert db.upsert(df, "series_values") == 3
    assert db.max_date("series_values", "fx_chf_per_usd") == "2026-11-24"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_every_fred_series_in_the_catalog_has_an_id():
    """Every fred series in the catalog has an id."""
    fred_series = catalog.by_provider("fred")
    assert len(fred_series) == 8
    assert all(s.remote_id and s.table == "series_values" for s in fred_series)
