"""App tests for the Data page and the "data is old" notice (step 8). No internet needed.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date, datetime, timedelta, timezone

import pandas as pd
from streamlit.testing.v1 import AppTest

from cocoa_risk import config, db


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def run_page(page: str | None = None) -> AppTest:
    """Start the app and switch to `page` if given."""
    at = AppTest.from_file(str(config.BASE_DIR / "app.py"), default_timeout=30)
    at.run()
    if page:
        at.switch_page(page).run()
    return at


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_notice_shows_when_never_updated(temp_db):
    """Notice shows when never updated."""
    at = run_page()
    assert not at.exception
    assert any("not been loaded" in w.value for w in at.warning)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_no_notice_after_a_fresh_update(temp_db):
    """No notice after a fresh update."""
    db.log_update("cocoa_close", "ok", 1, "")
    at = run_page()
    assert not at.warning


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_notice_shows_age_of_old_data(temp_db):
    """Notice shows age of old data."""
    old = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat(timespec="seconds")
    with db.connect() as conn:
        conn.execute("INSERT INTO update_log (source, run_at, rows_added, status) "
                     "VALUES ('cocoa_close', ?, 1, 'ok')", (old,))
    at = run_page()
    assert any("3 days old" in w.value for w in at.warning)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _html(at: AppTest) -> str:
    """All st.html bodies of the main area as one string."""
    return " ".join(e.proto.body for e in at.main if type(e).__name__ == "Html")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_page_renders_on_a_small_database(temp_db):
    """Data page renders on a small database."""
    db.upsert(pd.DataFrame({"date": ["2026-11-20", "2026-11-23"], "close": [5400.0, 5450.0]}), "prices")
    db.log_update("cocoa_close", "ok", 2, "")
    at = run_page("views/data.py")
    assert not at.exception and not at.error
    assert "Where every number comes from" in _html(at)
    assert len(at.dataframe) >= 1


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_page_on_an_empty_database(temp_db):
    """Data page on an empty database."""
    at = run_page("views/data.py")
    assert not at.exception and not at.error
    assert ">0</b>" in _html(at)  # the database tile shows 0 rows
    assert any("There is no data yet" in i.value for i in at.info)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _export_db():
    """Fill the test database with two weeks of prices and two RONI months."""
    days = pd.bdate_range("2025-12-29", "2026-01-09")
    db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "close": 5000.0}), "prices")
    db.replace_all(pd.DataFrame({"month": ["2025-12-01", "2026-01-01"], "season": ["NDJ", "DJF"],
                                 "roni": [1.0, 1.1]}), "enso")
    db.log_update("cocoa_close", "ok", 1, "")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_rejects_to_before_from(temp_db):
    """Export rejects to before from."""
    _export_db()
    at = run_page("views/data.py")
    at.date_input(key="crt_data_export_from").set_value(date(2026, 1, 9)).run()
    at.date_input(key="crt_data_export_to").set_value(date(2026, 1, 1)).run()
    assert any("must be on or after" in e.value for e in at.error)
    assert not at.get("download_button")
    assert at.segmented_control(key="crt_data_export_period").value is None  # own dates


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_needs_a_data_set(temp_db):
    """Export needs a data set."""
    _export_db()
    at = run_page("views/data.py")
    at.pills(key="crt_data_export_series").set_value([]).run()
    assert any("at least one" in i.value for i in at.info)
    assert not at.get("download_button")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_has_names_with_units_and_trading_days(temp_db):
    """Export has names with units and trading days."""
    _export_db()
    at = run_page("views/data.py")
    at.pills(key="crt_data_export_series").set_value(["cocoa_close", "roni"]).run()
    at.segmented_control(key="crt_data_export_period").set_value("All").run()
    assert at.date_input(key="crt_data_export_to").value == date(2026, 1, 9)
    preview = next(d.value for d in at.dataframe if list(d.value.columns)[0] == "Date")
    assert list(preview.columns) == ["Date", "Cocoa futures (CC=F) [USD/t]",
                                     "El Niño index (RONI) [°C anomaly]"]
    assert preview["Date"].iloc[0] == "2025-12-29"
    assert "10 rows × 3 columns" in _html(at)  # 10 trading days, no weekend rows
    assert at.get("download_button") and not at.exception
