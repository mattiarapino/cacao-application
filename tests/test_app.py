"""App tests (AppTest): the app starts, shows the frame and the Overview page after mockup V37.

These tests run the real app on the real database data/cocoa.db (read only).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import re
from html import escape
from datetime import date
import sys
import tomllib
import pytest
import pandas as pd
from pathlib import Path

from streamlit.testing.v1 import AppTest

# Make the project folder importable, so a plain `pytest` finds the cocoa_risk package.
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cocoa_risk import catalog, config, content, layout  # noqa: E402

# AppTest resolves relative paths against this test file, so the entrypoint is
# addressed via the project folder.
APP_FILE = str(config.BASE_DIR / "app.py")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _run_app() -> AppTest:
    """Run the app once and return the finished test run."""
    return AppTest.from_file(APP_FILE, default_timeout=30).run()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _html_bodies(at: AppTest) -> str:
    """The raw HTML of all st.html elements of a run, joined into one string."""
    return " ".join(e.proto.body for e in at.main if type(e).__name__ == "Html")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_app_runs_without_exception() -> None:
    """App runs without exception."""
    at = _run_app()
    assert not at.exception


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_header_and_footer_are_rendered() -> None:
    """Header with title, subtitle and "Data as of", footer with limits and providers."""
    html = _html_bodies(_run_app())
    assert 'class="crt-header"' in html
    assert config.APP_TITLE in html and config.APP_SUBTITLE in html
    assert "Data as of " in html
    links = [e.proto.label for e in _run_app().main if type(e).__name__ == "PageLink"]
    assert layout.FOOTER_LINK_LABEL in links  # new footer (decision E4)
    assert "crt-footer__providers" in html
    for name in catalog.PROVIDER_NAMES.values():  # all six providers, from the catalog
        assert name in html


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_sidebar_shows_only_navigation() -> None:
    """The sidebar contains exactly the navigation links from config.NAV_ITEMS and no other widgets."""
    at = _run_app()
    links = [e for e in at.sidebar if type(e).__name__ == "PageLink"]
    others = [e for e in at.sidebar if type(e).__name__ not in ("PageLink", "SpecialBlock")]
    assert [link.proto.label for link in links] == [item["title"] for item in config.NAV_ITEMS]
    assert others == []


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_overview_shows_all_sections() -> None:
    """Title, the three cards, chart, timing box, problem/solution, market, closing, sources."""
    at = _run_app()
    html = _html_bodies(at)
    for text in (content.HERO_TITLE.replace("'", "&#x27;"), content.PRICE_TITLE,
                 content.TIMING_TITLE, content.PROBLEM_TITLE, content.SOLUTION_TITLE,
                 content.MARKET_TITLE, "Cocoa prices will stay volatile", content.LIMITS):
        assert text in html, text
    assert len(at.get("plotly_chart")) == 1
    assert [e.label for e in at.expander] == [content.SOURCES_TITLE]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_sentence_is_computed_from_the_data() -> None:
    """The sentence under the chart contains the real peak, not a mockup value."""
    html = _html_bodies(_run_app())
    sentence = re.search(r"From 2000 to 2022 .*?difficult\.", html).group()
    assert "Its highest close was " in sentence and " USD on " in sentence
    assert "{" not in sentence  # every placeholder was filled


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_timing_reacts_to_the_quantity() -> None:
    """Changing the quantity changes the CHF amounts, but not the factor (R4)."""
    at = _run_app()
    result = lambda: re.search(r'class="crt-result"><b>(×[\d.]+)</b><p>(.*?)</p>', _html_bodies(at))  # noqa: E731
    factor, text = result().groups()
    assert "10,000 t" in text
    at.number_input(key="crt-qty").set_value(50_000).run()
    factor2, text2 = result().groups()
    assert "50,000 t" in text2 and factor2 == factor
    assert at.segmented_control(key="crt-qty-pick").value == 50_000
    at.number_input(key="crt-qty").set_value(1234).run()
    assert at.segmented_control(key="crt-qty-pick").value is None  # no quick pick matches
    at.segmented_control(key="crt-qty-pick").set_value(1_000).run()
    assert at.number_input(key="crt-qty").value == 1_000
    assert not at.exception


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_market_cards_show_live_values() -> None:
    """Market cards show live values."""
    html = _html_bodies(_run_app())
    for label in ("Cocoa price", "Rain vs. normal, Côte d&#x27;Ivoire", "Rain vs. normal, Ghana",
                  "El Niño index (RONI)"):
        assert label in html, label
    assert html.count('class="crt-spark"') == 2  # small rain lines in both countries
    assert "USD/t</span>" in html


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_sources_are_apa_with_retrieval_date() -> None:
    """Sources are apa with retrieval date."""
    at = _run_app()
    text = " ".join(m.value for m in at.expander[0].markdown)
    assert "{retrieved}" not in text
    assert re.search(r"Retrieved [A-Z][a-z]+ \d{1,2}, \d{4}, from https://finance\.yahoo\.com", text)
    entries = [s.split(".")[0] for s in content.SOURCES]
    assert entries == sorted(entries, key=str.lower)  # alphabetical (APA 7)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_theme_and_css_use_palette_only() -> None:
    """Theme colours and CSS colours are all taken from config.PALETTE (the team's strict palette)."""
    palette = {v.upper() for v in config.PALETTE.values()}
    theme = tomllib.loads((config.BASE_DIR / ".streamlit" / "config.toml").read_text())["theme"]
    for key in ("primaryColor", "backgroundColor", "secondaryBackgroundColor", "textColor"):
        assert theme[key].upper() in palette
    css = config.CSS_FILE.read_text(encoding="utf-8").upper()
    assert set(re.findall(r"#[0-9A-F]{6}", css)) <= palette
    for svg in (config.ASSETS_DIR / "img").glob("*.svg"):
        assert set(re.findall(r"#[0-9A-F]{6}", svg.read_text().upper())) <= palette, svg.name


# ---------- Price page (plan Price 8.3 and 8.5) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _price_page(at: AppTest | None = None) -> AppTest:
    """Open the Price page (after a first run of the app)."""
    at = at or _run_app()
    return at.switch_page("views/price.py").run()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _metric_values(at: AppTest) -> list[str]:
    """Big values of all key-figure cards on the page, in order."""
    return re.findall(r'crt-metric__value">([^<]*)<', _html_bodies(at))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _no_errors(at: AppTest) -> None:
    """Fail if the page raised or shows an error box."""
    assert not at.exception
    assert [e.value for e in at.error] == []


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_page_runs_and_shows_all_sections() -> None:
    """Price page runs and shows all sections."""
    from cocoa_risk import content_price as txt
    at = _price_page()
    _no_errors(at)
    html = _html_bodies(at)
    for title in (txt.TITLE, txt.VOL_TITLE, txt.HEAT_TITLE, txt.XC_TITLE, 'class="crt-events"'):
        assert title in html
    keys = {c.proto.id for c in at.get("plotly_chart")}
    assert len(at.get("plotly_chart")) == 4, keys


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_numbers_match_the_database() -> None:
    """Last close, highest close (All) and mean difference since 2015, recomputed with SQL."""
    import sqlite3
    with sqlite3.connect(config.DB_PATH) as conn:
        last = conn.execute("SELECT close FROM prices ORDER BY date DESC LIMIT 1").fetchone()[0]
        high, high_day = conn.execute(
            "SELECT close, date FROM prices ORDER BY close DESC, date LIMIT 1").fetchone()
    at = _price_page()
    at.segmented_control(key="crt_price_period_w").set_value("ALL").run()
    _no_errors(at)
    values = _metric_values(at)
    assert values[0] == f"{last:,.0f} USD/t"
    assert values[2] == f"{high:,.0f} USD/t"
    day = date.fromisoformat(high_day)
    assert f"{day.day} {day:%b %Y}" in _html_bodies(at)
    from cocoa_risk import price_logic, queries
    xc = queries.price_vs_imf()
    mean_abs = xc[xc["month"].dt.year >= 2015]["diff_pct"].abs().mean()
    assert values[-3] == f"{mean_abs:.1f} %"
    assert price_logic.crosscheck_stats(xc, xc)["mean_abs"] == mean_abs


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_currency_switch_changes_last_close_and_is_kept_across_pages() -> None:
    """Price currency switch changes last close and is kept across pages."""
    at = _price_page()
    usd = _metric_values(at)[0]
    at.segmented_control(key="crt_price_currency_w").set_value("CHF").run()
    at.segmented_control(key="crt_price_period_w").set_value("1Y").run()
    _no_errors(at)
    chf = _metric_values(at)[0]
    assert usd.endswith("USD/t") and chf.endswith("CHF/t") and usd != chf
    at.switch_page("views/home.py").run()
    at = _price_page(at)  # back to Price: both shared settings are kept (R4-S7)
    assert at.session_state["crt_currency"] == "CHF" and at.session_state["crt_period"] == "1Y"
    assert at.segmented_control(key="crt_price_currency_w").value == "CHF"
    assert at.segmented_control(key="crt_price_period_w").value == "1Y"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_short_period_changes_figures_but_crosscheck_keeps_12_months() -> None:
    """Price short period changes figures but crosscheck keeps 12 months."""
    at = _price_page()
    five_years = _metric_values(at)[1]
    at.segmented_control(key="crt_price_period_w").set_value("1M").run()
    _no_errors(at)
    assert _metric_values(at)[1] != five_years
    months = re.search(r"(\d+) months shown", _html_bodies(at))
    assert months and int(months.group(1)) >= 12


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_layers_off_hide_event_table_and_scale_log_runs() -> None:
    """Price layers off hide event table and scale log runs."""
    at = _price_page()
    at.pills(key="crt_price_layers").set_value([]).run()
    at.segmented_control(key="crt_price_scale").set_value("Log").run()
    _no_errors(at)
    assert 'class="crt-events"' not in _html_bodies(at)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_custom_period_and_wrong_order() -> None:
    """Price custom period and wrong order."""
    at = _price_page()
    at.segmented_control(key="crt_price_period_w").set_value("CUSTOM").run()
    at.date_input(key="crt_price_custom_start").set_value(date(2024, 1, 1)).run()
    at.date_input(key="crt_price_custom_end").set_value(date(2024, 12, 31)).run()
    _no_errors(at)
    assert "Cocoa price, Jan 2024 to Dec 2024" in _html_bodies(at)
    at.date_input(key="crt_price_custom_start").set_value(date(2025, 1, 1)).run()
    _no_errors(at)
    assert any("start date must be before" in i.value for i in at.info)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_heatmap_view_switch() -> None:
    """Price heatmap view switch."""
    at = _price_page()
    at.segmented_control(key="crt_price_heatmap_view").set_value("level").run()
    _no_errors(at)
    assert "monthly mean" in _html_bodies(at)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_page_on_an_empty_database(temp_db) -> None:
    """No data at all: a calm notice instead of an error."""
    from cocoa_risk import content_price as txt
    at = _price_page()
    _no_errors(at)
    assert any(txt.NO_DATA_AT_ALL in i.value for i in at.info)


# ---------- Supply & climate page (plan Supply 8.3) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _supply_page(at: AppTest | None = None) -> AppTest:
    """Open the Supply page (after a first run of the app)."""
    at = at or _run_app()
    return at.switch_page("views/supply.py").run()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_page_runs_and_shows_all_sections() -> None:
    """Supply page runs and shows all sections."""
    from cocoa_risk import content_supply as txt
    at = _supply_page()
    _no_errors(at)
    html = _html_bodies(at)
    for title in (txt.TITLE, txt.GEO_TITLE, txt.COND_TITLE, txt.MAIN_TITLE, txt.ENSO_TITLE,
                  txt.LIMITS_TITLE, txt.SEASON_TITLE["rain"], txt.HEAT_TITLE["rain"]):
        assert title in html, title
    assert len(at.get("plotly_chart")) == 7  # 2 maps, main, season, El Niño, heatmap, share bar


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_rain_figure_equals_home_and_changes_with_the_country() -> None:
    """Supply rain figure equals home and changes with the country."""
    from cocoa_risk import home_logic, queries
    at = _supply_page()
    civ = _metric_values(at)[3]  # 3 fixed facts first, then rain
    expected = home_logic.fmt_pct(queries.weather("CIV", "rain").iloc[-1]["anomaly"], 0)
    assert civ == expected
    assert f'">{expected}</span>' in _html_bodies(_run_app())  # the same figure on Home
    at.segmented_control(key="crt_supply_country").set_value("GHA").run()
    _no_errors(at)
    assert _metric_values(at)[3] == home_logic.fmt_pct(
        queries.weather("GHA", "rain").iloc[-1]["anomaly"], 0)
    assert _metric_values(at)[3] != civ


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_settings_all_run_and_period_is_shared_with_price() -> None:
    """Supply settings all run and period is shared with price."""
    at = _supply_page()
    at.segmented_control(key="crt_supply_variable").set_value("temperature").run()
    at.segmented_control(key="crt_supply_country").set_value("both").run()
    at.segmented_control(key="crt_supply_period_w").set_value("ALL").run()
    at.pills(key="crt_supply_layers").set_value([]).run()
    at.toggle(key="crt_supply_heat_values").set_value(True).run()
    at.segmented_control(key="crt_supply_share_season").set_value("2023/24").run()
    _no_errors(at)
    assert "2023/24: 2.12 of 4.37" in _html_bodies(at)
    at = _price_page(at)  # Price offers "ALL" as well: the period is kept (R4-S7)
    assert at.segmented_control(key="crt_price_period_w").value == "ALL"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_page_on_an_empty_database(temp_db) -> None:
    """No weather and no prices: one calm notice instead of an error."""
    from cocoa_risk import content_supply as txt
    at = _supply_page()
    _no_errors(at)
    assert any(txt.NO_WEATHER in i.value for i in at.info)
    assert txt.TITLE in _html_bodies(at)


# ---------- Compare page (plan Compare 8.3 and 8.5) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _compare_page(at: AppTest | None = None) -> AppTest:
    """Open the Compare page (in a fresh app unless one is given)."""
    at = at or _run_app()
    return at.switch_page("views/compare.py").run()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _chart_keys(at: AppTest) -> list[str]:
    """Element ids of all Plotly charts on the current page."""
    return [c.proto.id for c in at.get("plotly_chart")]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_page_runs_and_shows_all_sections() -> None:
    """Compare page runs and shows all sections."""
    from cocoa_risk import content_compare as txt
    at = _compare_page()
    _no_errors(at)
    html = _html_bodies(at)
    for title in (txt.TITLE, txt.MAIN_TITLE, txt.EPI_TITLE, txt.CORR_TITLE, txt.DETAIL_TITLE,
                  txt.KNOW_TITLE, "Cocoa ×", "of 14"):
        assert title in html, title
    assert len(at.get("plotly_chart")) == 5


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_remove_and_fourth_series_warns() -> None:
    """Compare remove and fourth series warns."""
    from cocoa_risk import content_compare as txt
    at = _compare_page()
    at.button(key="crt_compare_rm_coffee").click().run()
    _no_errors(at)
    assert at.session_state["crt_compare_series"] == ["fx_chf_per_usd", "rain_CIV"]
    assert txt.FREE_SLOT in _html_bodies(at) and "1 place left" in _html_bodies(at)
    at.pills(key="crt_compare_pick_Commodities_w").set_value(["brent"]).run()
    assert at.session_state["crt_compare_slots"]["brent"] == 0  # the freed place
    at.pills(key="crt_compare_pick_Shares_w").set_value(["lindt"]).run()
    _no_errors(at)
    assert any(txt.WARN_FULL in w.value for w in at.warning)
    assert at.session_state["crt_compare_series"] == ["fx_chf_per_usd", "rain_CIV", "brent"]
    at.button(key="crt_compare_clear").click().run()
    _no_errors(at)
    assert at.session_state["crt_compare_series"] == []
    assert any(txt.NOTHING_PICKED in i.value for i in at.info)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_absolute_values_show_one_chart_per_series() -> None:
    """Compare absolute values show one chart per series."""
    at = _compare_page()
    at.segmented_control(key="crt_compare_mode").set_value("absolute").run()
    _no_errors(at)
    keys = " ".join(_chart_keys(at))
    assert keys.count("crt-compare-chart-abs-") == 4 and "crt-compare-chart-main" not in keys


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_levels_change_the_verdict_and_hide_the_check() -> None:
    """Compare levels change the verdict and hide the check."""
    from cocoa_risk import content_compare as txt
    at = _compare_page()
    assert "Check: the same method" in _html_bodies(at)
    at.segmented_control(key="crt_compare_basis").set_value("levels").run()
    _no_errors(at)
    html = _html_bodies(at)
    assert "trend over the same years" in html and "Check: the same method" not in html


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_numbers_match_an_independent_calculation() -> None:
    """'N of 14' and the strongest pair for 5Y and All, recomputed with plain pandas (8.5)."""
    import itertools
    from cocoa_risk import config, queries, state
    m = queries.compare_monthly()
    zero = set(config.COMPARE_CROSSES_ZERO)
    chg = pd.DataFrame({c: (m[c].dropna().diff() if c in zero else m[c].dropna().pct_change())
                        for c in m.columns})
    at = _compare_page()
    for code in ("5Y", "ALL"):
        at.segmented_control(key="crt_compare_period_w").set_value(code).run()
        _no_errors(at)
        start, end = state.period_range(code, queries.last_price_date())
        win = chg[(chg.index >= pd.Timestamp(start or "1900-01-01")) & (chg.index <= pd.Timestamp(end))]
        rs = {c: win["cocoa_close"].corr(win[c]) for c in win.columns if c != "cocoa_close"}
        count = sum(abs(r) < 0.2 for r in rs.values())
        assert f"{count} of 14" in _html_bodies(at), code
        best = max(((a, b, win[[a, b]].dropna().corr().iloc[0, 1])
                    for a, b in itertools.combinations([c for c in win.columns if c != "cocoa_close"], 2)
                    if len(win[[a, b]].dropna()) >= 24), key=lambda t: abs(t[2]))
        assert f"r = {best[2]:+.2f}".replace("-", "−") in _html_bodies(at), code


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_episode_surge_is_plus_315_percent() -> None:
    """Compare episode surge is plus 315 percent."""
    at = _compare_page()
    assert "cocoa rose by 315 %" in _html_bodies(at)
    at.segmented_control(key="crt_compare_episode").set_value("Covid shock").run()
    _no_errors(at)
    assert "From Jan 2020 to Apr 2020" in _html_bodies(at)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_detail_lag_and_series_choice() -> None:
    """Compare detail lag and series choice."""
    at = _compare_page()
    assert at.selectbox(key="crt_compare_detail").value == "barry_callebaut"  # largest |r| (C7)
    at.selectbox(key="crt_compare_detail").set_value("roni").run()
    at.segmented_control(key="crt_compare_lag").set_value(3).run()
    _no_errors(at)
    assert "El Niño index (RONI) (3 months earlier) and cocoa" in _html_bodies(at)
    at.selectbox(key="crt_compare_detail").set_value("cftc_net_noncomm").run()
    assert "Funds tend to follow the price trend" in _html_bodies(at)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_keeps_period_and_series_across_pages() -> None:
    """Compare keeps period and series across pages."""
    at = _compare_page()
    at.segmented_control(key="crt_compare_period_w").set_value("10Y").run()
    at.button(key="crt_compare_rm_coffee").click().run()
    at = _price_page(at)
    assert at.segmented_control(key="crt_price_period_w").value == "5Y"  # Price has no 10Y
    at = _compare_page(at)
    assert at.segmented_control(key="crt_compare_period_w").value == "10Y"
    assert at.session_state["crt_compare_series"] == ["fx_chf_per_usd", "rain_CIV"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_page_on_an_empty_database(temp_db) -> None:
    """Compare page on an empty database."""
    from cocoa_risk import content_compare as txt
    at = _compare_page()
    _no_errors(at)
    assert any(txt.NO_DATA in i.value for i in at.info)


# ---------- Procurement page (plan 8.4 / 8.6) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture
def copy_db(tmp_path, monkeypatch):
    """A copy of the real database: the form and delete tests never write to data/cocoa.db."""
    import shutil
    target = tmp_path / "copy.db"
    shutil.copy(config.DB_PATH, target)
    monkeypatch.setattr(config, "DB_PATH", target)
    return target


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _procurement_page(at: AppTest | None = None) -> AppTest:
    """Open the Procurement page (in a fresh app unless one is given)."""
    at = at or _run_app()
    return at.switch_page("views/procurement.py").run()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _explains(at: AppTest) -> list[str]:
    """Texts of all explanation sentences (crt-explain) on the page."""
    return re.findall(r'crt-explain">([^<]*)<', _html_bodies(at))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_page_runs_and_shows_all_sections() -> None:
    """Procurement page runs and shows all sections."""
    from cocoa_risk import content_procurement as txt
    at = _procurement_page()
    _no_errors(at)
    body = _html_bodies(at)
    for anchor, *_ in txt.STEPS:
        assert f'href="#{anchor}"' in body and f'id="{anchor}"' in body
    assert {c.proto.id for c in at.get("plotly_chart")} and len(at.get("plotly_chart")) == 4
    assert len(_metric_values(at)) == 4


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_numbers_match_an_independent_calculation() -> None:
    """Cost today, 3-month range and replay recomputed here from SQL (plan 8.6)."""
    import sqlite3

    import numpy as np
    with sqlite3.connect(config.DB_PATH) as conn:
        closes = pd.read_sql("SELECT date, close FROM prices ORDER BY date", conn)
        fx = pd.read_sql("SELECT date, value FROM series_values WHERE series_id = "
                         "'fx_chf_per_usd' AND value IS NOT NULL ORDER BY date", conn)
    last = closes["close"].iloc[-1]
    c = closes["close"].to_numpy()
    moves = (c[63:] / c[:-63] - 1) * 100
    p5, p95 = np.percentile(moves, [5, 95])
    q = 10_000
    at = _procurement_page()
    values = _metric_values(at)
    assert values[2] == f"USD {q * last / 1e6:,.1f} m"
    lo, hi = q * last * (1 + p5 / 100) / 1e6, q * last * (1 + p95 / 100) / 1e6
    assert values[3] == f"USD {lo:,.1f}–{hi:,.1f} m"
    at.segmented_control(key="crt_procurement_currency_w").set_value("CHF").run()
    _no_errors(at)
    assert _metric_values(at)[2] == f"CHF {q * last * fx['value'].iloc[-1] / 1e6:,.1f} m"
    # Replay over 6 months: waiting is riskier than spreading.
    sentence = next(e for e in _explains(at) if e.startswith("Over 6 months"))
    wait, spread = (float(x) for x in re.findall(r"up to \+([\d.]+)", sentence))
    assert wait > spread > 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_zero_quantity_and_falling_scenario() -> None:
    """Procurement zero quantity and falling scenario."""
    from cocoa_risk import content_procurement as txt
    at = _procurement_page()
    at.slider(key="crt_procurement_change").set_value(-20).run()
    _no_errors(at)
    assert any(e.startswith("Since 2000, the price fell by 20") for e in _explains(at))
    at.number_input(key="crt_procurement_qty").set_value(0).run()
    _no_errors(at)
    assert sum(txt.ZERO_QUANTITY in i.value for i in at.info) >= 2
    assert at.segmented_control(key="crt_procurement_qty_pick").value is None
    at.segmented_control(key="crt_procurement_qty_pick").set_value(50_000).run()
    assert at.number_input(key="crt_procurement_qty").value == 50_000


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_form_saves_rejects_and_shows_on_price(copy_db) -> None:
    """Procurement form saves rejects and shows on price."""
    from cocoa_risk import queries
    before = len(queries.purchases())
    at = _procurement_page()
    at.number_input(key="crt_proc_f_qty").set_value(0)
    at.button(key="FormSubmitter:crt_proc_form-Save decision").click().run()
    assert at.error and len(queries.purchases()) == before  # quantity 0 is refused
    at.number_input(key="crt_proc_f_qty").set_value(1_500)
    at.text_input(key="crt_proc_f_note").set_value("Test buy")
    at.button(key="FormSubmitter:crt_proc_form-Save decision").click().run()
    _no_errors(at)
    buys = queries.purchases()
    assert len(buys) == before + 1 and buys.iloc[0]["note"] == "Test buy"
    assert buys.iloc[0]["price_usd_t"] == queries.price()["close"].iloc[-1]  # close of the day
    assert len(at.dataframe[0].value) == before + 1
    at.segmented_control(key="crt_procurement_currency_w").set_value("CHF").run()
    at = _price_page(at)  # currency kept, the purchase is on the Price chart
    assert at.session_state["crt_currency"] == "CHF"
    assert any('"My purchase"' in c.proto.spec for c in at.get("plotly_chart"))
    at = _procurement_page(at)
    assert at.segmented_control(key="crt_procurement_currency_w").value == "CHF"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_delete_asks_for_confirmation(copy_db) -> None:
    """Selecting a row enables delete; the button opens the confirm dialog. The delete itself
    runs inside the dialog (a fragment), which AppTest cannot rerun alone: see the e2e test."""
    from cocoa_risk import db, queries
    db.add_purchase("2026-03-10", 2_000, 3_300, "to delete")
    at = _procurement_page()
    assert at.button(key="crt_proc_delete").disabled
    at.session_state["crt_procurement_table"] = {"selection": {"rows": [0], "columns": [],
                                                               "cells": []}}
    at.run()
    at.button(key="crt_proc_delete").click().run()
    _no_errors(at)
    assert {"crt_proc_del_yes", "crt_proc_del_no"} <= {b.key for b in at.button}
    assert len(queries.purchases()) == 1  # nothing deleted before the confirmation


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_page_on_an_empty_database(temp_db) -> None:
    """Procurement page on an empty database."""
    from cocoa_risk import content_procurement as txt
    at = _procurement_page()
    _no_errors(at)
    assert any(txt.NO_DATA in i.value for i in at.info)


# ---------- Data page (plan Data 8.4 / 8.6) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _data_page(at: AppTest | None = None) -> AppTest:
    """Open the Data page (in a fresh app unless one is given)."""
    at = at or _run_app()
    return at.switch_page("views/data.py").run()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _overview_rows(at: AppTest) -> pd.DataFrame:
    """The data set table of the Data page."""
    return next(d.value for d in at.dataframe if "Data set" in d.value.columns)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_page_numbers_match_the_database() -> None:
    """Rows, newest value, file size and log checks recomputed with SQL (plan 8.6)."""
    import sqlite3
    with sqlite3.connect(config.DB_PATH) as conn:
        rows = sum(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                   for t in ("prices", "weather_daily", "enso", "series_values"))
        checks = conn.execute("SELECT COUNT(*) FROM update_log").fetchone()[0]
        # The database tile shows the newest value of any table (weather can be a day
        # ahead of the last price), as in queries.db_summary.
        newest = max(conn.execute(f"SELECT MAX({c}) FROM {t}").fetchone()[0] or ""
                     for t, c in (("prices", "date"), ("weather_daily", "date"),
                                  ("enso", "month"), ("series_values", "date")))
    at = _data_page()
    _no_errors(at)
    body = _html_bodies(at)
    assert f"<b>{rows:,}</b>" in body
    assert f"{config.DB_PATH.stat().st_size / 1e6:.1f} MB" in body
    assert f"holds {checks:,} checks" in body
    assert pd.Timestamp(newest).strftime("%-d %b %Y") in body
    assert _overview_rows(at)["Rows"].sum() == rows  # the table adds up to the database


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_filters_search_and_details() -> None:
    """Data filters search and details."""
    at = _data_page()
    at.pills(key="crt_data_provider").set_value("fred").run()
    _no_errors(at)
    assert len(_overview_rows(at)) == 8
    assert 'crt-pipe__node crt-pipe__node--on' in _html_bodies(at)  # source highlighted
    at.pills(key="crt_data_topic").set_value("Shares").run()   # topic resets the source
    assert at.pills(key="crt_data_provider").value is None and len(_overview_rows(at)) == 2
    at.pills(key="crt_data_topic").set_value("All").run()
    at.text_input(key="crt_data_search").set_value("sugar").run()
    assert _overview_rows(at)["Data set"].tolist() == ["Sugar"]
    at.session_state["crt_data_open"] = "sugar"
    at.run()
    _no_errors(at)
    body = _html_bodies(at)
    assert "about 35 days after the month" in body and "Compare" in body
    assert any(c.proto.id for c in at.get("plotly_chart"))


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_references_filter_letters_and_jump() -> None:
    """Data references filter letters and jump."""
    from cocoa_risk import references
    at = _run_app()
    at.query_params["jump"] = "limits"
    at = _data_page(at)
    body = _html_bodies(at)
    assert "scrollIntoView" in body and "jump" not in at.query_params
    assert "Yahoo Finance. (2026c). <i>Cocoa futures (CC=F)</i>" in body
    assert f"{len(references.REFERENCES)} of {len(references.REFERENCES)} references" in body
    at.pills(key="crt_data_ref_type").set_value("soft").run()
    assert "4 of " in _html_bodies(at)  # Claude, yfinance, Streamlit, scikit-learn
    assert "about one week later" in _html_bodies(at)  # delay from the catalog


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_update_with_one_source_offline(copy_db, monkeypatch) -> None:
    """A source that does not answer: its row shows the failure, the rest goes on."""
    from cocoa_risk import catalog, update
    results = [update.UpdateResult(s.series_id, s.name, "offline" if s.provider == "fred" else "ok",
                                   0, "No connection" if s.provider == "fred" else "")
               for s in catalog.SERIES]
    monkeypatch.setattr(update, "update_all", lambda progress=None: results)
    at = _data_page()
    at.button(key="crt-data-update").click().run()
    assert not at.exception
    body = _html_bodies(at)
    assert '<span class="crt-sq crt-sq--fail"></span>FRED' in body
    assert body.count("No answer. The ") == 1
    assert "FRED did not answer. The app keeps working with the FRED data stored until" in body


# ---------- Model page (R5) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _model_page(at: AppTest | None = None) -> AppTest:
    """Open the Model page; training needs a longer timeout."""
    at = at or _run_app()
    return at.switch_page("views/model.py").run(timeout=60)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_model_page_runs_and_shows_all_sections() -> None:
    """Model page runs and shows all sections."""
    from cocoa_risk import content_model as txt
    from cocoa_risk import queries
    from cocoa_risk import model_logic as ml
    at = _model_page()
    _no_errors(at)
    body = _html_bodies(at)
    for anchor, *_ in txt.STEPS:
        assert f'href="#{anchor}"' in body and f'id="{anchor}"' in body
    for title in (txt.TODAY_TITLE, txt.HOW_TITLE, txt.DETAILS_TITLE, txt.HIST_TITLE, txt.DRIVERS_TITLE,
                  txt.TEST_TITLE, txt.FOOT_TITLE):
        assert escape(title) in body
    assert len(at.get("plotly_chart")) == 4
    values = _metric_values(at)
    r = queries.model_results()
    assert len(values) == 4 and values[0] == f"±{r['swing']:.1f} %" and values[2] == r["level"]
    assert escape(txt.TEST_SENTENCE.format(**ml.test_summary(r["metrics"]))) in body
    assert "Breiman (2001)" in body and "Pedregosa et al. (2011)" in body


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_model_page_on_an_empty_database(temp_db) -> None:
    """Model page on an empty database."""
    from cocoa_risk import content_model as txt
    at = _model_page()
    _no_errors(at)
    assert any(txt.NO_MODEL in i.value for i in at.info)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_shows_the_model_hint_with_the_same_swing() -> None:
    """Procurement shows the model hint with the same swing."""
    from cocoa_risk import content_model as txt
    from cocoa_risk import queries
    at = _procurement_page()
    _no_errors(at)
    body = _html_bodies(at)
    assert txt.PROC_TITLE in body
    assert f"±{queries.model_results()['swing']:.1f} %" in body


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_model_retrain_button_trains_again() -> None:
    """Model retrain button trains again."""
    from cocoa_risk import content_model as txt
    at = _model_page()
    assert "RandomForestRegressor" not in _html_bodies(at)  # readable name, not the class
    assert "Random forest regressor (scikit-learn" in _html_bodies(at)
    at.button(key="crt_model_retrain").click().run(timeout=60)
    _no_errors(at)
    assert [t.value for t in at.toast] == [txt.RETRAINED]
