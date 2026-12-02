"""Tests for the SQLite layer (cocoa_risk/db.py), step 1 of the data layer plan.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import sqlite3

import pandas as pd
import pytest

from cocoa_risk import catalog, config, db


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_init_creates_tables_points_and_catalog(temp_db):
    """Init creates tables points and catalog."""
    with sqlite3.connect(temp_db) as conn:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
        n_points = conn.execute("SELECT COUNT(*) FROM weather_points").fetchone()[0]
        n_series = conn.execute("SELECT COUNT(*) FROM series_catalog").fetchone()[0]
    for name in ["prices", "weather_points", "weather_daily", "enso", "series_catalog",
                 "series_values", "purchases", "update_log", "weather_country_daily"]:
        assert name in tables
    assert n_points == len(config.WEATHER_POINTS) == 6
    assert n_series == len(catalog.SERIES)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_init_is_safe_to_run_twice(temp_db):
    """Init is safe to run twice."""
    db.upsert(pd.DataFrame({"date": ["2026-01-05"], "close": [5000.0]}), "prices")
    db.init_db()  # second start of the app must not delete data
    assert db.max_date("prices") == "2026-01-05"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_upsert_counts_only_new_rows_and_overwrites(temp_db):
    """Upsert counts only new rows and overwrites."""
    first = pd.DataFrame({"date": ["2026-01-05", "2026-01-06"], "close": [5000.0, 5100.0]})
    assert db.upsert(first, "prices") == 2
    # One day overlaps (corrected value), one day is new.
    second = pd.DataFrame({"date": ["2026-01-06", "2026-01-07"], "close": [5150.0, 5200.0]})
    assert db.upsert(second, "prices") == 1
    df = db.read("SELECT date, close FROM prices ORDER BY date")
    assert df["close"].tolist() == [5000.0, 5150.0, 5200.0]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_upsert_series_values_and_max_date_per_series(temp_db):
    """Upsert series values and max date per series."""
    df = pd.DataFrame({"date": ["2026-01-01", "2026-02-01"], "series_id": ["sugar", "sugar"],
                       "value": [17.1, 17.5]})
    db.upsert(df, "series_values")
    assert db.max_date("series_values", "sugar") == "2026-02-01"
    assert db.max_date("series_values", "brent") is None


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_unknown_series_is_rejected_by_foreign_key(temp_db):
    """Unknown series is rejected by foreign key."""
    bad = pd.DataFrame({"date": ["2026-01-01"], "series_id": ["does_not_exist"], "value": [1.0]})
    with pytest.raises(sqlite3.IntegrityError):
        db.upsert(bad, "series_values")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_invalid_price_is_rejected(temp_db):
    """Invalid price is rejected."""
    with pytest.raises(sqlite3.IntegrityError):
        db.upsert(pd.DataFrame({"date": ["2026-01-05"], "close": [-1.0]}), "prices")
    assert db.max_date("prices") is None  # nothing half-written


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_weather_view_averages_points_per_country(temp_db):
    """Weather view averages points per country."""
    df = pd.DataFrame({
        "date": ["2026-01-01"] * 3,
        "point_id": ["civ_soubre", "civ_daloa", "gha_kumasi"],
        "precip_mm": [10.0, 20.0, 5.0],
        "temp_mean_c": [26.0, 27.0, None],  # missing values are allowed
        "soil_moisture": [0.3, 0.3, 0.2],
    })
    db.upsert(df, "weather_daily")
    view = db.read("SELECT country, precip_mm, n_points FROM weather_country_daily ORDER BY country")
    assert view.to_dict("records") == [
        {"country": "CIV", "precip_mm": 15.0, "n_points": 2},
        {"country": "GHA", "precip_mm": 5.0, "n_points": 1},
    ]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_replace_all_keeps_old_data_if_new_data_is_invalid(temp_db):
    """Replace all keeps old data if new data is invalid."""
    good = pd.DataFrame({"month": ["2026-01-01"], "season": ["DJF"], "roni": [1.2]})
    db.replace_all(good, "enso")
    bad = pd.DataFrame({"month": ["2026-02-01"], "season": ["JFM"], "roni": [None]})
    with pytest.raises(sqlite3.IntegrityError):
        db.replace_all(bad, "enso")
    assert db.read("SELECT month FROM enso")["month"].tolist() == ["2026-01-01"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_update_log_and_last_update(temp_db):
    """Update log and last update."""
    assert db.last_update() is None
    db.log_update("fred", "offline", 0, "no internet")
    assert db.last_update() is None  # only successful runs count as "data as of"
    db.log_update("fred", "ok", 12, "")
    assert db.last_update() is not None


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchases_add_and_delete(temp_db):
    """Purchases add and delete."""
    pid = db.add_purchase("2026-11-20", 50, 5400, "test")
    assert len(db.read("SELECT * FROM purchases")) == 1
    db.delete_purchase(pid)
    assert db.read("SELECT * FROM purchases").empty


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_parameters_prevent_sql_injection(temp_db):
    # A malicious note is stored as plain text, the table survives.
    """Parameters prevent sql injection."""
    db.add_purchase("2026-11-20", 1, 5000, "x'); DROP TABLE purchases; --")
    assert len(db.read("SELECT * FROM purchases WHERE note LIKE ?", ("%DROP%",))) == 1


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_purchases_show_in_queries_and_bad_quantity_is_refused(temp_db):
    """Purchases show in queries and bad quantity is refused."""
    from cocoa_risk import queries
    pid = db.add_purchase("2026-11-20", 500, 5400, "Easter")
    assert queries.purchases()["id"].tolist() == [pid]
    with pytest.raises(sqlite3.IntegrityError):
        db.add_purchase("2026-11-20", 0, 5400, "")
    db.delete_purchase(pid)
    assert queries.purchases().empty
