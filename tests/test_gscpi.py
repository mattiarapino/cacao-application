"""Tests for the GSCPI loader (cocoa_risk/sources/gscpi.py), step 10. Uses the file saved in step 0.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date
from pathlib import Path

import pytest

from cocoa_risk import catalog, db
from cocoa_risk.sources import gscpi

FIXTURE = Path(__file__).parent / "fixtures" / "gscpi_data.xlsx"


@pytest.mark.skipif(not FIXTURE.exists(), reason="sample file from step 0 not present")
def test_parse_real_file():
    df = gscpi.parse(FIXTURE.read_bytes(), "gscpi")
    assert len(df) > 300
    assert df["date"].iloc[0].startswith("1998")
    assert df["date"].str.endswith("-01").all()  # stored as first day of the month
    assert df["value"].between(-5, 10).all()


@pytest.mark.skipif(not FIXTURE.exists(), reason="sample file from step 0 not present")
def test_fetch_filters_period_and_fits_into_db(monkeypatch, temp_db):
    class Fake:
        content = FIXTURE.read_bytes()

    monkeypatch.setattr(gscpi.http, "get", lambda url, params=None: Fake())
    df = gscpi.fetch(catalog.SERIES_BY_ID["gscpi"], date(2020, 1, 15), date(2020, 12, 31))
    assert df["date"].tolist()[0] == "2020-01-01" and len(df) == 12
    assert db.upsert(df, "series_values") == 12
