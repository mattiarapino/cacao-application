"""Unit tests of cocoa_risk/data_logic.py (plan Data 8.1). Small tables, values by hand.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import pandas as pd

from cocoa_risk import catalog, config, data_logic as dl
from cocoa_risk.update import UpdateResult

CHECKED = date(2026, 11, 24)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_freshness_status() -> None:
    """freshness_status says ok or wait, given frequency and publication delay."""
    assert dl.freshness_status("B", 0, date(2026, 11, 23), "ok", CHECKED) == "ok"
    assert dl.freshness_status("B", 0, date(2026, 11, 10), "ok", CHECKED) == "wait"
    # Monthly with 35 days delay: two months old is fine, four months old is waiting.
    assert dl.freshness_status("M", 35, date(2026, 9, 1), "ok", CHECKED) == "ok"
    assert dl.freshness_status("M", 35, date(2026, 7, 1), "ok", CHECKED) == "wait"
    assert dl.freshness_status("W", 3, date(2026, 11, 17), "ok", CHECKED) == "ok"
    assert dl.freshness_status("B", 0, date(2026, 11, 23), "offline", CHECKED) == "fail"
    assert dl.freshness_status("B", 0, None, None, CHECKED) == "none"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_next_expected() -> None:
    """next_expected names the date the next value of a series is due."""
    assert dl.next_expected("M", 35, date(2026, 9, 1)) == "early Dec 2026"   # RONI Sep 2026
    assert dl.next_expected("B", 0, date(2026, 11, 20)) == "23 Nov 2026"     # Friday -> Monday
    assert dl.next_expected("M", 7, date(2026, 10, 1)) == "early Dec 2026"   # GSCPI


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _overview() -> pd.DataFrame:
    """Overview table like queries.data_overview, built from the catalog."""
    return pd.DataFrame([{"series_id": s.series_id, "name": s.name, "source": s.provider,
                          "unit": s.unit, "category": s.category, "freq_code": s.frequency,
                          "frequency": "monthly" if s.frequency == "M" else "trading day",
                          "first": date(2000, 1, 1), "last": date(2026, 9, 1) if s.frequency == "M"
                          else date(2026, 11, 20), "rows": 100, "status_text": "Up to date"}
                         for s in catalog.SERIES])


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _results(fail: str | None = None, rows: int = 2) -> list[UpdateResult]:
    """One update result per series; the provider `fail` is offline."""
    return [UpdateResult(s.series_id, s.name, "offline" if s.provider == fail else "ok",
                         0 if s.provider == fail else rows, "") for s in catalog.SERIES]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_group_results_one_row_per_provider() -> None:
    """Group results one row per provider."""
    groups = dl.group_results(_results("fred"), _overview())
    assert [g["provider"] for g in groups] == list(catalog.PROVIDER_NAMES)
    fred = groups[1]
    assert fred["status"] == "fail" and fred["series"] == 8
    assert fred["text"] == "No answer. The 800 stored rows stay in use."
    assert sum(g["rows_added"] for g in groups) == 2 * 7
    quiet = dl.group_results(_results(rows=0), _overview())
    assert quiet[3]["text"] == "No new value. Next one due early Dec 2026."  # NOAA


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_update_summary_texts() -> None:
    """update_summary writes the right sentence for nothing new, all new and one failed source."""
    o = _overview()
    assert dl.update_summary(dl.group_results(_results(rows=0), o), o) == \
        "All 6 sources checked. Everything stored is already the newest data."
    assert dl.update_summary(dl.group_results(_results(), o), o) == "All 6 sources checked, 30 new rows."
    one = dl.update_summary(dl.group_results(_results("fred"), o), o)
    assert one.startswith("5 of 6 sources updated, 14 new rows. FRED did not answer.")
    assert "stored until 20 Nov 2026" in one and one.endswith("Try again later.")
    every = [UpdateResult(s.series_id, s.name, "offline", 0, "") for s in catalog.SERIES]
    assert "Is the internet connection on?" in dl.update_summary(dl.group_results(every, o), o)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_overview_table_search_filters_and_formats() -> None:
    """Overview table search filters and formats."""
    o = _overview()
    assert len(dl.overview_table(o, "fx")) == 3
    assert len(dl.overview_table(o, provider="fred")) == 8
    assert len(dl.overview_table(o, topic="Shares")) == 2
    t = dl.overview_table(o)
    assert t.loc[t["series_id"] == "sugar", "Newest"].item() == "Sep 2026"
    assert t.loc[t["series_id"] == "cocoa_close", "Newest"].item() == "20 Nov 2026"
    assert dl.overview_table(o, "no such thing").empty


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_page_usage_counts_only_given_pages() -> None:
    """Page usage counts only given pages."""
    usage = dl.page_usage(catalog.SERIES_PAGES, ["home", "compare", "model"])
    assert usage == {"home": 4, "compare": 14, "model": 6}
    pages = {i.get("url_path", "home") for i in config.NAV_ITEMS} | {"model"}
    assert all(set(p) <= pages for p in catalog.SERIES_PAGES.values())
    assert set(catalog.SERIES_PAGES) == set(catalog.SERIES_BY_ID)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_period_validation_and_table() -> None:
    """Export period validation and table."""
    assert dl.export_period("5Y", date(2026, 11, 24), date(1950, 1, 1)) == \
        (date(2021, 11, 24), date(2026, 11, 24))
    assert dl.export_period("All", date(2026, 11, 24), date(1950, 1, 1))[0] == date(1950, 1, 1)
    assert dl.validate_export([], date(2026, 1, 1), date(2026, 2, 1)) == "Pick at least one data set."
    assert "on or after" in dl.validate_export(["x"], date(2026, 2, 1), date(2026, 1, 1))
    assert dl.validate_export(["x"], date(2026, 1, 1), date(2026, 1, 1)) is None
    wide = pd.DataFrame({"date": pd.to_datetime(["2026-01-02", "2026-01-05"]), "a": [1.0, 2.0]})
    out = dl.export_table(wide, {"a": "A [USD/t]"})
    assert list(out.columns) == ["Date", "A [USD/t]"] and out["Date"].tolist() == ["2026-01-02", "2026-01-05"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_texts_for_details_and_limits() -> None:
    """Texts for details and limits."""
    assert dl.publication_text("M", 35) == "about 35 days after the month"
    assert dl.publication_text("B", 0) == "same day"
    assert dl.gap_text("B", 6) == "6 days between two values (weekends and holidays)"
    assert dl.gap_text("M", 31) == "none, no month missing"
    assert dl.lag_phrase(["fx_chf_per_usd", "brent"]) == "about one week"
    assert dl.lag_phrase(["roni"]) == "about one month"
    assert dl.topic_of("Equity") == "Shares" and dl.topic_of("Fuel") == "Commodities"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_reference_usage_finds_quoted_keys() -> None:
    """Reference usage finds quoted keys."""
    texts = {"Home": 'source_line(["yahoo_ccf"])', "Price": "'imf_cocoa', yahoo_ccf_x"}
    assert dl.reference_usage(["yahoo_ccf", "imf_cocoa"], texts) == \
        {"yahoo_ccf": ["Home"], "imf_cocoa": ["Price"]}
