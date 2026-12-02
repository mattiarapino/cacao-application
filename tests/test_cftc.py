"""Tests for the CFTC loader (cocoa_risk/sources/cftc.py), step 9. Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import pytest

from cocoa_risk import catalog, db
from cocoa_risk.sources import cftc

ROWS = [
    {"report_date_as_yyyy_mm_dd": "2026-11-10T00:00:00.000",
     "noncomm_positions_long_all": "40000", "noncomm_positions_short_all": "30000"},
    {"report_date_as_yyyy_mm_dd": "2026-11-17T00:00:00.000",
     "noncomm_positions_long_all": "35000", "noncomm_positions_short_all": "38000"},
]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_parse_computes_net_position():
    """Parse computes net position."""
    df = cftc.parse(ROWS, "cftc_net_noncomm")
    assert df["date"].tolist() == ["2026-11-10", "2026-11-17"]
    assert df["value"].tolist() == [10000, -3000]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_parse_reports_missing_fields():
    """Parse reports missing fields."""
    with pytest.raises(ValueError):
        cftc.parse([{"report_date_as_yyyy_mm_dd": "2026-11-10"}], "cftc_net_noncomm")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fetch_filters_by_contract_and_period(monkeypatch, temp_db):
    """Fetch filters by contract and period."""
    seen = {}

    class Fake:
        """Stand-in for the HTTP response of the CFTC API."""
        def json(self):
            """Return the prepared rows like requests would."""
            return ROWS

    def fake_get(url, params=None):
        """Record the query and return the fake answer instead of calling the API."""
        seen.update(params)
        return Fake()

    monkeypatch.setattr(cftc.http, "get", fake_get)
    df = cftc.fetch(catalog.SERIES_BY_ID["cftc_net_noncomm"], date(2026, 11, 1), date(2026, 11, 24))
    assert seen["cftc_contract_market_code"] == "073732"
    assert "2026-11-01" in seen["$where"]
    assert db.upsert(df, "series_values") == 2
