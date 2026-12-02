"""Tests for the NOAA RONI loader (cocoa_risk/sources/noaa.py), step 5. Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from cocoa_risk import db
from cocoa_risk.sources import noaa

# Shape of the real file (checked on 24.11.2026).
SAMPLE = """ SEAS   YR   ANOM
  DJF 1950  -1.53
  JFM 1950  -1.34
  NDJ 1950  -0.80
  JAS 2026   1.69
  ASO 2026   1.97
"""


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_parse_maps_seasons_to_their_middle_month():
    """Parse maps seasons to their middle month."""
    df = noaa.parse(SAMPLE)
    assert df["month"].tolist() == ["1950-01-01", "1950-02-01", "1950-12-01",
                                    "2026-08-01", "2026-09-01"]
    assert df["roni"].iloc[-1] == 1.97


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_missing_value_marker_is_dropped():
    """Missing value marker is dropped."""
    df = noaa.parse(SAMPLE + "  SON 2026 -99.90\n")
    assert "2026-10-01" not in df["month"].tolist()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_phase_thresholds():
    """phase gives El Niño, La Niña or Neutral at the ±0.5 thresholds."""
    assert noaa.phase(1.97) == "El Niño"
    assert noaa.phase(0.2) == "Neutral"
    assert noaa.phase(-0.5) == "La Niña"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_enso_replaces_table(temp_db):
    """replace_all stores the parsed RONI table; its newest month is found again."""
    db.replace_all(noaa.parse(SAMPLE), "enso")
    assert db.max_date("enso") == "2026-09-01"
