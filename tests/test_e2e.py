"""Click test (end-to-end): open the app in a real browser and use it like a person would.

The other tests call the Python code directly. This test starts the app with
`streamlit run`, opens it in a headless Chromium browser (Playwright), clicks
through the pages and checks what a user would see: no error boxes, working
navigation, the export with its checks and a CSV file that really downloads.

The app runs on a small test database (environment variable CRT_DB_PATH), so the
real data/cocoa.db is never changed and no internet is needed.

Run it with the other tests (`python -m pytest`) or alone (`python -m pytest tests/test_e2e.py`).
It is skipped if Playwright is not installed.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import csv
import re
import io
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd
import pytest

sync_api = pytest.importorskip("playwright.sync_api")

from cocoa_risk import config, db  # noqa: E402

APP_DIR = Path(__file__).resolve().parent.parent


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _free_port() -> int:
    """A free local port for the test server."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _fill_test_database(path: Path) -> None:
    """Two weeks of cocoa prices around New Year, two El Niño months and an update log entry.

    Also January 2023 and December 2024 with prices and CHF rates, the two months of
    "What timing costs" on the Overview page (3,000 and 12,000 USD/t, 0.9 CHF per USD).
    """
    old_path = config.DB_PATH
    config.DB_PATH = path
    try:
        db.init_db()
        days = pd.bdate_range("2025-12-29", "2026-01-09")
        db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"),
                                "close": [5000.0 + 10 * i for i in range(len(days))]}), "prices")
        for start, end, close in (("2023-01-02", "2023-01-31", 3000.0), ("2024-12-02", "2024-12-31", 12000.0)):
            month = pd.bdate_range(start, end).strftime("%Y-%m-%d")
            db.upsert(pd.DataFrame({"date": month, "close": close}), "prices")
            db.upsert(pd.DataFrame({"date": month, "series_id": "fx_chf_per_usd", "value": 0.9}),
                      "series_values")
        # IMF cocoa price for the cross-check on the Price page: 10 % below CC=F in
        # January 2023 and December 2024, 2 % below in the two newest months.
        db.upsert(pd.DataFrame({"date": ["2023-01-01", "2024-12-01", "2025-12-01", "2026-01-01"],
                                "series_id": "imf_cocoa",
                                "value": [3000 / 1.1, 12000 / 1.1, 5010 / 1.02, 5060 / 1.02]}),
                  "series_values")
        db.replace_all(pd.DataFrame({"month": ["2025-12-01", "2026-01-01"], "season": ["NDJ", "DJF"],
                                     "roni": [1.0, 1.1]}), "enso")
        db.log_update("cocoa_close", "ok", len(days), "")  # fresh data: no "data is old" notice
    finally:
        config.DB_PATH = old_path


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _serve(test_db: Path, extra_env: dict | None = None):
    """Start the app on a free port with the given database; yields the URL, then stops it."""
    port = _free_port()
    env = {**os.environ, "CRT_DB_PATH": str(test_db), **(extra_env or {})}
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.headless", "true",
         "--server.port", str(port), "--browser.gatherUsageStats", "false"],
        cwd=APP_DIR, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{port}"
    try:
        for _ in range(60):  # wait up to 30 s until the server answers
            try:
                urllib.request.urlopen(url + "/_stcore/health", timeout=1)
                break
            except OSError:
                time.sleep(0.5)
        else:
            pytest.fail("The app did not start within 30 seconds.")
        yield url
    finally:
        server.terminate()
        server.wait(timeout=10)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture(scope="module")
def app_url(tmp_path_factory):
    """The app on the test database (no weather)."""
    test_db = tmp_path_factory.mktemp("e2e") / "e2e.db"
    _fill_test_database(test_db)
    yield from _serve(test_db)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _add_test_weather(path: Path) -> None:
    """Made-up daily weather 1991 to 9 January 2026 at the 6 locations (for the Supply page).

    Rain follows the two rainy seasons with a fixed random noise; the last 30 days get
    less rain at the Côte d'Ivoire points, so the page has a "drier" case to show.
    """
    import numpy as np
    old_path = config.DB_PATH
    config.DB_PATH = path
    try:
        points = db.read("SELECT point_id FROM weather_points")  # created by init_db
        days = pd.date_range("1991-01-01", "2026-01-09", freq="D")
        rng = np.random.default_rng(7)
        season = 4 + 3 * np.sin(2 * np.pi * (days.day_of_year.to_numpy() - 80) / 182.5)
        for i, pid in enumerate(points["point_id"]):
            rain = np.clip(season + rng.normal(0, 2, len(days)), 0, None)
            if pid.startswith("civ"):
                rain[-30:] *= 0.5
            temp = 26 + np.sin(2 * np.pi * days.day_of_year.to_numpy() / 365) + rng.normal(0, 0.5, len(days))
            db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "point_id": pid,
                                    "precip_mm": rain.round(1), "temp_mean_c": temp.round(1)}),
                      "weather_daily")
    finally:
        config.DB_PATH = old_path


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture(scope="module")
def supply_url(tmp_path_factory):
    """The app on the test database plus made-up weather (Supply page)."""
    test_db = tmp_path_factory.mktemp("e2e_supply") / "e2e.db"
    _fill_test_database(test_db)
    _add_test_weather(test_db)
    yield from _serve(test_db)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture
def page(app_url):
    """A fresh browser tab with a normal laptop screen size, opened on the start page."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        tab.goto(app_url)
        _wait_until_ready(tab)
        yield tab
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _wait_until_ready(tab) -> None:
    """Wait until Streamlit has finished running the page script."""
    tab.wait_for_selector('[data-testid="stApp"]')
    tab.wait_for_function(
        "() => !document.querySelector('[data-testid=\"stStatusWidget\"]')", timeout=20_000)
    tab.wait_for_timeout(300)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _no_error_on_page(tab) -> None:
    """Fail if Streamlit shows a Python traceback."""
    assert tab.locator('[data-testid="stException"]').count() == 0, "The page shows a Python error."


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _open_data_page(tab) -> None:
    """Click Data in the sidebar and wait until the page is drawn."""
    tab.locator('[data-testid="stSidebar"]').get_by_role("link", name="Data", exact=True).click()
    tab.get_by_role("heading", name="Where every number comes from").wait_for()
    _wait_until_ready(tab)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _set_date(tab, label: str, value: str) -> None:
    """Type a date such as "01.06.2026" into a date field.

    Streamlit's date field has three parts (day, month, year); each part gets its
    own digits, like a person typing with the keyboard.
    """
    day, month, year = value.split(".")
    for part, digits in (("day", day), ("month", month), ("year", year)):
        tab.get_by_role("spinbutton", name=f"{part}, {label}", exact=True).click()
        tab.keyboard.type(digits)
    tab.keyboard.press("Escape")  # close the calendar if it opened


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _export_box(tab):
    """Locator of the CSV export section."""
    return tab.locator(".st-key-crt-box-data-export")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_home_page_opens_without_errors(page):
    """Home page opens without errors."""
    _no_error_on_page(page)
    page.get_by_role("link", name="Data").first.wait_for()  # the navigation is there


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_overview_timing_reacts_to_quick_picks_and_typing(page):
    """The quantity in "What timing costs" changes the CHF amounts, not the factor (R4)."""
    result = page.locator(".crt-result")
    assert "×4.0" in result.inner_text()  # 12,000 / 3,000 at the same CHF rate
    assert "10,000 t" in result.inner_text()
    page.get_by_role("radio", name="50,000").click()
    _wait_until_ready(page)
    assert page.get_by_label("Quantity in tonnes").input_value() == "50000"
    # 50,000 t x 3,000 USD x 0.9 = CHF 135.0 m in January 2023.
    assert page.get_by_text("CHF 135.0 m").count() == 1
    assert "×4.0" in result.inner_text()
    field = page.get_by_label("Quantity in tonnes")
    field.fill("1000")
    field.press("Enter")
    _wait_until_ready(page)
    assert "1,000 t" in result.inner_text()
    assert page.get_by_role("radio", name="1,000").get_attribute("aria-checked") == "true"
    _no_error_on_page(page)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_overview_market_cards_handle_missing_weather(page):
    """The test database has no weather: the rain cards show a dash instead of an error."""
    page.locator(".crt-metric__label").nth(3).wait_for()  # the cards come last; wait for all four
    for label in ("Cocoa price", "Rain vs. normal, Ghana", "El Niño index (RONI)"):
        assert page.get_by_text(label).count() >= 1
    assert page.get_by_text("no data yet").count() == 2
    _no_error_on_page(page)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_overview_on_a_phone(app_url):
    """On a phone the header is not hidden by Streamlit's top bar and the menu arrow is visible."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 390, "height": 844})
        tab.goto(app_url)
        _wait_until_ready(tab)
        _no_error_on_page(tab)
        title = tab.locator(".crt-header__title").bounding_box()
        arrow = tab.locator('[data-testid="stExpandSidebarButton"]')
        box = arrow.bounding_box()
        assert box["x"] + box["width"] <= title["x"], "The menu arrow covers the title."
        icon_color = arrow.locator('[data-testid="stIconMaterial"]').evaluate(
            "e => getComputedStyle(e).color")
        assert icon_color == "rgb(255, 255, 255)", "The menu arrow is not visible on the dark header."
        header = tab.locator(".crt-header__bar").bounding_box()
        assert header["height"] <= 80, "The header is too tall on a phone."
        arrow.click()
        tab.get_by_role("link", name="Data").first.wait_for()
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_navigation_to_the_data_page(page):
    """Navigation to the data page."""
    _open_data_page(page)
    _no_error_on_page(page)
    for heading in ("Sources, database, pages", "Update", "All data sets", "Download the data",
                    "Limits of this tool", "Sources and references"):
        assert page.get_by_role("heading", name=heading).count() >= 1
    # Readable provider names instead of code names.
    assert page.get_by_text("Yahoo Finance").count() >= 1
    assert page.get_by_text("R2-S").count() == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_refuses_to_date_before_from_date(page):
    """Export refuses to date before from date."""
    _open_data_page(page)
    _export_box(page).scroll_into_view_if_needed()
    _set_date(page, "From", "06.01.2026")
    _wait_until_ready(page)
    _set_date(page, "To", "01.01.2026")
    _wait_until_ready(page)
    assert page.get_by_text('"To" must be on or after "From".').is_visible()
    assert page.get_by_role("button", name="Download CSV").count() == 0


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_needs_a_data_set(page):
    """Export needs a data set."""
    _open_data_page(page)
    box = _export_box(page)
    box.scroll_into_view_if_needed()
    for name in ("Cocoa futures (CC=F)", "USD/CHF"):  # remove the two preselected data sets
        box.get_by_role("button", name=name, exact=True).click()
        _wait_until_ready(page)
    assert page.get_by_text("Pick at least one data set.").is_visible()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_export_downloads_a_csv_with_units_and_trading_days(page):
    """Export downloads a csv with units and trading days."""
    _open_data_page(page)
    box = _export_box(page)
    box.scroll_into_view_if_needed()
    box.get_by_role("button", name="USD/CHF", exact=True).click()  # keep only CC=F
    _wait_until_ready(page)
    _set_date(page, "From", "29.12.2025")
    _wait_until_ready(page)
    _set_date(page, "To", "09.01.2026")
    _wait_until_ready(page)
    assert box.get_by_text("10 rows × 2 columns").count() == 1
    with page.expect_download() as info:
        page.get_by_role("button", name="Download CSV").click()
    download = info.value
    assert download.suggested_filename == "cocoa_data_2025-12-29_2026-01-09.csv"
    rows = list(csv.reader(io.StringIO(Path(download.path()).read_text(encoding="utf-8"))))
    assert rows[0] == ["Date", "Cocoa futures (CC=F) [USD/t]"]
    dates = [r[0] for r in rows[1:]]
    assert dates[0] == "2025-12-29" and dates[-1] == "2026-01-09"
    assert all(pd.Timestamp(d).day_of_week < 5 for d in dates)  # no weekends
    _no_error_on_page(page)


# Every request goes to a closed local port, so the app is offline on any computer.
OFFLINE = {k: "http://127.0.0.1:9" for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy",
                                             "https_proxy", "ALL_PROXY", "all_proxy")}


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture(scope="module")
def offline_url(tmp_path_factory):
    """The app on its own test database, with no internet (update must fail cleanly)."""
    test_db = tmp_path_factory.mktemp("e2e_offline") / "e2e.db"
    _fill_test_database(test_db)
    yield from _serve(test_db, {**OFFLINE, "NO_PROXY": "", "no_proxy": ""})


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_data_update_offline_source_filter_bar_click_and_footer_jump(offline_url):
    """Without internet the update fails cleanly and the app goes on (R2-S5)."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.goto(offline_url)
        _wait_until_ready(page)
        _offline_flow(page)
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _offline_flow(page) -> None:
    """Run the update without internet and check the message."""
    _open_data_page(page)
    page.get_by_role("button", name="Update data").click()
    page.get_by_text("Is the internet connection on?").first.wait_for(timeout=120_000)
    _wait_until_ready(page)
    _no_error_on_page(page)
    assert page.locator(".crt-table .crt-sq--fail").count() >= 1
    # A source in the filter highlights it in the pipeline and filters the table.
    page.locator(".st-key-crt_data_provider").get_by_text("FRED", exact=True).click()
    _wait_until_ready(page)
    assert page.locator(".crt-pipe__node--on").inner_text().startswith("FRED")
    page.locator(".st-key-crt_data_provider").get_by_text("FRED", exact=True).click()
    _wait_until_ready(page)
    # A bar in the time axis opens its details.
    chart = page.locator(".st-key-crt-data-chart-coverage .js-plotly-plot").first
    chart.evaluate("e => e.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(300)
    bar = chart.locator(".bars .point").first
    bar.click(force=True)
    _wait_until_ready(page)
    assert page.locator(".st-key-crt-data-detail").count() == 1
    # The footer link "Limits & sources" from another page lands on the limits.
    page.locator('[data-testid="stSidebar"]').get_by_role("link", name="Price", exact=True).click()
    _wait_until_ready(page)
    page.get_by_role("link", name="Not investment advice · Limits & sources").click()
    page.get_by_role("heading", name="Limits of this tool").wait_for()
    _wait_until_ready(page)
    page.wait_for_timeout(1500)
    top = page.locator("#limits").bounding_box()["y"]
    assert 0 <= top < 500, top
    _no_error_on_page(page)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("width", [390, 768, 1280, 1920])
def test_data_page_fits_every_screen(app_url, width):
    """Pipeline stacks on phones, nothing runs over the right edge."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": width, "height": 1000})
        tab.goto(app_url.rstrip("/") + "/data")
        _wait_until_ready(tab)
        tab.get_by_role("heading", name="Where every number comes from").wait_for()
        _no_error_on_page(tab)
        tab.wait_for_timeout(800)
        overflow = tab.evaluate(
            "() => [...document.querySelectorAll('[data-testid=\"stMain\"] *')]"
            ".filter(e => e.getBoundingClientRect().right > window.innerWidth + 1"
            " && e.offsetParent !== null && !e.closest('.js-plotly-plot')"
            " && !e.closest('[data-testid=\"stDataFrame\"]'))"
            ".map(e => e.className + ': ' + (e.innerText || '').slice(0, 40))")
        assert overflow == [], f"Elements run over the right edge at {width} px: {overflow}"
        browser.close()


# ---------- Price page (plan Price 8.4) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _open_price_page(tab) -> None:
    """Open the Price page from the sidebar (opening the sidebar first on phones)."""
    link = tab.locator('[data-testid="stSidebar"]').get_by_role("link", name="Price", exact=True)
    if link.bounding_box()["x"] < 0:  # the sidebar starts closed on small screens
        tab.locator('[data-testid="stExpandSidebarButton"]').click()
        tab.wait_for_timeout(500)
    link.click()
    tab.get_by_role("heading", name="How the cocoa price moved").wait_for()
    _wait_until_ready(tab)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _click_option(tab, label: str) -> None:
    """Click a segmented-control or pill option by its visible label."""
    tab.locator('[data-testid="stMain"]').get_by_text(label, exact=True).first.click()
    _wait_until_ready(tab)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_page_settings_hover_heatmap_and_csv(page):
    """Price page settings hover heatmap and csv."""
    errors = []
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    _open_price_page(page)
    _no_error_on_page(page)
    first_value = page.locator(".crt-metric__value").first
    assert first_value.inner_text().endswith("USD/t")
    for label in ("1M", "6M", "1Y", "All", "5Y", "Log", "Linear", "Events", "Contract rolls",
                  "My purchases", "Events"):
        _click_option(page, label)
        _no_error_on_page(page)
    _click_option(page, "CHF")
    assert first_value.inner_text().endswith("CHF/t")
    _click_option(page, "USD")
    # Hover in the middle of the price chart shows a date and a price.
    chart = page.locator(".st-key-crt-box-price-chart .js-plotly-plot").first
    chart.scroll_into_view_if_needed()
    box = chart.locator(".nsewdrag").first.bounding_box()  # the plot area
    hover = ""
    for share in [i / 100 for i in range(99, 0, -2)]:  # the test data has gaps: try spots
        page.mouse.move(box["x"] + box["width"] * share, box["y"] + box["height"] * 0.45)
        page.wait_for_timeout(150)
        hover = page.locator(".st-key-crt-box-price-chart .hoverlayer").text_content()
        if hover:
            break
    assert "USD/t" in hover and re.search(r"\d{2} [A-Z][a-z]{2} 20\d\d", hover), hover
    _click_option(page, "Price level")
    assert page.get_by_text("monthly mean").count() >= 1
    _click_option(page, "Change vs. month before")
    page.get_by_text("Show the data as a table").click()
    with page.expect_download() as info:
        page.get_by_role("button", name="Download CSV").click()
    download = info.value
    assert download.suggested_filename.startswith("cocoa_crosscheck_")
    rows = list(csv.reader(io.StringIO(Path(download.path()).read_text(encoding="utf-8"))))
    assert rows[0] == ["Month", "CC=F [USD/t]", "IMF [USD/t]", "Difference [%]"]
    assert len(rows) - 1 >= 4  # all months with an IMF value (fewer than 12 exist)
    _no_error_on_page(page)
    assert errors == [], errors


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_price_settings_stay_when_switching_pages(page):
    """Price settings stay when switching pages."""
    _open_price_page(page)
    _click_option(page, "CHF")
    _click_option(page, "1Y")
    page.get_by_role("link", name="Home").first.click()
    _wait_until_ready(page)
    _open_price_page(page)
    assert page.locator(".crt-metric__value").first.inner_text().endswith("CHF/t")
    assert "1 year" in page.locator(".crt-metric__label").nth(1).inner_text()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("width", [390, 768, 1280, 1920])
def test_price_page_fits_every_screen(app_url, width):
    """Nothing runs over the right edge, and the side labels stay inside the charts."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": width, "height": 1000})
        tab.goto(app_url)
        _wait_until_ready(tab)
        _open_price_page(tab)
        _no_error_on_page(tab)
        overflow = tab.evaluate(
            "() => [...document.querySelectorAll('[data-testid=\"stMain\"] *')]"
            ".filter(e => e.getBoundingClientRect().right > window.innerWidth + 1"
            " && e.offsetParent !== null && !e.closest('.js-plotly-plot')).length")
        assert overflow == 0, f"{overflow} elements run over the right edge at {width} px"
        for label in ("Median",):
            text = tab.locator(".js-plotly-plot .annotation-text", has_text=label).first
            svg = text.locator("xpath=ancestor::*[local-name()='svg'][1]")
            t, s = text.bounding_box(), svg.bounding_box()
            assert t["x"] + t["width"] <= s["x"] + s["width"] + 1, f"{label} is cut off"
        browser.close()


# ---------- Supply & climate page ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _open_supply_page(tab) -> None:
    """Open the Supply page from the sidebar (opening the sidebar first on phones)."""
    link = tab.locator('[data-testid="stSidebar"]').get_by_role("link", name="Supply & climate",
                                                                exact=True)
    if link.bounding_box()["x"] < 0:  # the sidebar starts closed on small screens
        tab.locator('[data-testid="stExpandSidebarButton"]').click()
        tab.wait_for_timeout(500)
    link.click()
    tab.get_by_role("heading", name="Will West Africa deliver the next harvest?").wait_for()
    _wait_until_ready(tab)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_page_without_weather_shows_a_notice(page):
    """Supply page without weather shows a notice."""
    _open_supply_page(page)
    _no_error_on_page(page)
    assert page.get_by_text("There is no weather data yet").count() == 1


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_page_settings_map_click_and_layers(supply_url):
    """Supply page settings map click and layers."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        tab.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        tab.goto(supply_url)
        _wait_until_ready(tab)
        _open_supply_page(tab)
        _no_error_on_page(tab)
        rain = tab.locator(".st-key-crt-kpis-supply-cond .crt-metric__value").first
        civ = rain.inner_text()
        assert civ.startswith("−")  # the test data has half the rain at the CIV points
        assert tab.locator(".st-key-crt-kpis-supply-cond .crt-metric__label").first \
            .inner_text().startswith("Drier")
        for label in ("Ghana", "Temperature", "5Y", "Since 2000", "Both", "Rain", "El Niño phases",
                      "Mark extremes", "2023/24", "None"):
            _click_option(tab, label)
            _no_error_on_page(tab)
        _click_option(tab, "Côte d'Ivoire")
        assert rain.inner_text() == civ
        # Clicking a weather point on the map marks it (the table follows).
        chart = tab.locator(".st-key-crt-supply-map-points .js-plotly-plot").first
        chart.scroll_into_view_if_needed()
        tab.locator(".st-key-crt-supply-map-points .scatterlayer .trace").nth(2) \
            .locator(".point").first.click(force=True)
        _wait_until_ready(tab)
        _no_error_on_page(tab)
        tab.get_by_text("Show values", exact=True).click()
        _wait_until_ready(tab)
        _no_error_on_page(tab)
        assert errors == [], errors
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("width", [390, 768, 1280, 1920])
def test_supply_page_fits_every_screen(supply_url, width):
    """Nothing runs over the right edge on phone, tablet, laptop and large screen."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": width, "height": 1000})
        tab.goto(supply_url)
        _wait_until_ready(tab)
        _open_supply_page(tab)
        _no_error_on_page(tab)
        tab.locator(".js-plotly-plot").first.wait_for()  # charts load a moment after the text
        tab.wait_for_timeout(1000)
        overflow = tab.evaluate(
            "() => [...document.querySelectorAll('[data-testid=\"stMain\"] *')]"
            ".filter(e => e.getBoundingClientRect().right > window.innerWidth + 1"
            " && e.offsetParent !== null && !e.closest('.js-plotly-plot')"
            " && !e.closest('[data-testid=\"stDataFrame\"]'))"
            ".map(e => e.className + ': ' + (e.innerText || '').slice(0, 40))")
        assert overflow == [], f"Elements run over the right edge at {width} px: {overflow}"
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("opener", ["price", "supply"])
def test_settings_bar_stays_under_the_header_when_scrolling(supply_url, opener):
    """Laptop: the settings bar sticks right under the header; phone: it scrolls away."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        for width, sticky in ((1280, True), (390, False)):
            tab = browser.new_page(viewport={"width": width, "height": 800})
            tab.goto(supply_url)
            _wait_until_ready(tab)
            (_open_price_page if opener == "price" else _open_supply_page)(tab)
            tab.mouse.move(width * 0.7, 500)
            tab.mouse.wheel(0, 2500)
            tab.wait_for_timeout(800)
            header, bar = tab.evaluate(
                "() => [document.querySelector('.st-key-crt-header-wrap').getBoundingClientRect()"
                ".bottom, document.querySelector('[class*=\"st-key-crt-setbar-\"]')"
                ".getBoundingClientRect().top]")
            assert (abs(bar - header) <= 1) is sticky, (width, header, bar)
            tab.close()
        browser.close()


# ---------- Compare page ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _add_compare_series(path: Path) -> None:
    """Made-up history 2018 to 9 January 2026: cocoa, coffee, EUR/USD, Lindt and El Niño.

    Enough months for correlations (at least 24), episodes and the detail view.
    """
    import numpy as np
    old_path = config.DB_PATH
    config.DB_PATH = path
    try:
        rng = np.random.default_rng(11)
        days = pd.bdate_range("2018-01-01", "2026-01-09")
        walk = lambda start, sd: start * np.cumprod(1 + rng.normal(0, sd, len(days)))  # noqa: E731
        db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "close": walk(2500, 0.015)}),
                  "prices")
        for sid, start, sd in (("fx_usd_per_eur", 1.1, 0.004), ("lindt", 90000, 0.01)):
            db.upsert(pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "series_id": sid,
                                    "value": walk(start, sd)}), "series_values")
        months = pd.date_range("2018-01-01", "2025-12-01", freq="MS")
        db.upsert(pd.DataFrame({"date": months.strftime("%Y-%m-%d"), "series_id": "coffee",
                                "value": 150 * np.cumprod(1 + rng.normal(0, 0.04, len(months)))}),
                  "series_values")
        db.replace_all(pd.DataFrame({"month": months.strftime("%Y-%m-%d"), "season": "XXX",
                                     "roni": np.sin(np.arange(len(months)) / 6)}), "enso")
    finally:
        config.DB_PATH = old_path


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture(scope="module")
def compare_url(tmp_path_factory):
    """The app on the test database plus made-up weather and a longer history (Compare page)."""
    test_db = tmp_path_factory.mktemp("e2e_compare") / "e2e.db"
    _fill_test_database(test_db)
    _add_test_weather(test_db)
    _add_compare_series(test_db)
    yield from _serve(test_db)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _open_compare_page(tab) -> None:
    """Open the Compare page from the sidebar (opening the sidebar first on phones)."""
    link = tab.locator('[data-testid="stSidebar"]').get_by_role("link", name="Compare", exact=True)
    if link.bounding_box()["x"] < 0:  # the sidebar starts closed on small screens
        tab.locator('[data-testid="stExpandSidebarButton"]').click()
        tab.wait_for_timeout(500)
    link.click()
    tab.get_by_role("heading", name="What moves with cocoa?").wait_for()
    _wait_until_ready(tab)
    tab.locator(".st-key-crt-box-compare-main .js-plotly-plot").first.wait_for()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_compare_pick_hover_episodes_click_detail_and_csv(compare_url):
    """Compare pick hover episodes click detail and csv."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1280, "height": 900}, accept_downloads=True)
        errors = []
        tab.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        tab.goto(compare_url)
        _wait_until_ready(tab)
        _open_compare_page(tab)
        _no_error_on_page(tab)
        main = tab.locator('[data-testid="stMain"]')
        # Remove Coffee with ×, add Lindt in the freed place, a 4th series gives the hint.
        tab.locator(".st-key-crt_compare_rm_coffee button").first.click()
        _wait_until_ready(tab)
        assert main.get_by_text("+ Pick a series below").count() == 1
        _click_option(tab, "Lindt")
        assert main.get_by_text("All 3 places are taken. Click × to swap a series.").count() == 1
        _click_option(tab, "EUR/USD")
        assert main.get_by_text("All 3 places are taken. Remove a series").count() == 1
        _no_error_on_page(tab)
        # Hover in chart 3 shows the date and every value with its unit, also the strip.
        chart = tab.locator(".st-key-crt-box-compare-main .js-plotly-plot").first
        chart.scroll_into_view_if_needed()
        box = chart.locator(".nsewdrag").first.bounding_box()
        tab.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5)
        tab.wait_for_timeout(300)
        hover = tab.locator(".st-key-crt-box-compare-main .hoverlayer").text_content()
        assert re.search(r"\d{2} [A-Z][a-z]{2} 20\d\d", hover), hover
        assert "USD/t" in hover and "CHF per USD" in hover and "mm vs. normal" in hover, hover
        # Episodes, basis, a click in the correlation list, the time delay.
        for label in ("Covid shock", "Selected period", "Cocoa surge", "Price levels",
                      "Monthly changes", "3 months"):
            _click_option(tab, label)
            _no_error_on_page(tab)
        tab.locator(".st-key-crt_compare_lag").get_by_text("0", exact=True).click()
        _wait_until_ready(tab)
        corr = tab.locator(".st-key-crt-compare-chart-corr .js-plotly-plot").first
        corr.scroll_into_view_if_needed()
        detail = tab.locator('.st-key-crt-box-compare-detail .crt-explain').first
        before = detail.inner_text()
        points = corr.locator(".scatterlayer .trace").nth(1).locator(".point")
        for i in range(points.count()):
            points.nth(i).click(force=True)
            _wait_until_ready(tab)
            if detail.inner_text() != before:
                break
        assert detail.inner_text() != before, "a click in the list picks the detail series"
        _no_error_on_page(tab)
        # CSV of the view.
        tab.locator(".st-key-crt-setbar-compare").scroll_into_view_if_needed()
        with tab.expect_download() as info:
            tab.get_by_role("button", name="Download view (CSV)").click()
        download = info.value
        assert download.suggested_filename == "cocoa_compare_2026-01-09.csv"
        rows = list(csv.reader(io.StringIO(Path(download.path()).read_text(encoding="utf-8"))))
        assert rows[0][0] == "Date" and rows[0][1].startswith("Cocoa futures [index, ")
        assert "Rain Côte d'Ivoire [mm vs. normal]" in rows[0]
        assert errors == [], errors
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("width", [390, 768, 1280, 1920])
def test_compare_page_fits_every_screen(compare_url, width):
    """Places, chips and charts wrap cleanly; nothing runs over the right edge."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": width, "height": 1000})
        tab.goto(compare_url)
        _wait_until_ready(tab)
        _open_compare_page(tab)
        _no_error_on_page(tab)
        tab.wait_for_timeout(1000)
        overflow = tab.evaluate(
            "() => [...document.querySelectorAll('[data-testid=\"stMain\"] *')]"
            ".filter(e => e.getBoundingClientRect().right > window.innerWidth + 1"
            " && e.offsetParent !== null && !e.closest('.js-plotly-plot'))"
            ".map(e => e.className + ': ' + (e.innerText || '').slice(0, 40))")
        assert overflow == [], f"Elements run over the right edge at {width} px: {overflow}"
        labels = tab.locator(".st-key-crt-box-compare-main .annotation-text")
        boxes = [labels.nth(i).bounding_box() for i in range(labels.count())]
        ends = sorted((b for b in boxes if b and b["x"] > width * 0.5), key=lambda b: b["y"])
        for a, b in zip(ends, ends[1:]):
            assert a["y"] + a["height"] <= b["y"] + 1, "line names overlap"
        browser.close()


# ---------- Procurement (plan 8.5) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _open_procurement_page(tab) -> None:
    """Open the Procurement page from the sidebar (opening the sidebar first on phones)."""
    link = tab.locator('[data-testid="stSidebar"]').get_by_role("link", name="Procurement",
                                                                exact=True)
    if link.bounding_box()["x"] < 0:  # the sidebar starts closed on small screens
        tab.locator('[data-testid="stExpandSidebarButton"]').click()
        tab.wait_for_timeout(500)
    link.click()
    tab.get_by_role("heading", name="Know what a purchase costs before you buy").wait_for()
    _wait_until_ready(tab)
    tab.locator(".st-key-crt-proc-chart-fx .js-plotly-plot").first.wait_for()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _slider_value(tab) -> str:
    """Current value of the price change slider."""
    return tab.locator('.st-key-crt_procurement_change input[type="range"]').input_value()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_settings_heatmap_steps_and_record(compare_url):
    """Procurement settings heatmap steps and record."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        tab.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        tab.goto(compare_url)
        _wait_until_ready(tab)
        _open_procurement_page(tab)
        _no_error_on_page(tab)
        main = tab.locator('[data-testid="stMain"]')
        # Quantity typed, then a quick pick, then the currency.
        qty = tab.locator(".st-key-crt_procurement_qty input")
        qty.fill("2500")
        qty.press("Enter")
        _wait_until_ready(tab)
        assert main.get_by_text("Cost of 2,500 t today").count() == 1
        _click_option(tab, "50,000")
        assert main.get_by_text("Cost of 50,000 t today").count() == 1
        tab.locator(".st-key-crt-setbar-procurement").get_by_text("CHF", exact=True).click()
        _wait_until_ready(tab)
        assert tab.locator(".crt-metric__value").nth(2).inner_text().startswith("CHF ")
        # Slider with the keyboard, horizon, months of the replay.
        thumb = tab.locator('.st-key-crt_procurement_change input[type="range"]')
        thumb.focus()
        for _ in range(5):
            thumb.press("ArrowLeft")
        _wait_until_ready(tab)
        assert _slider_value(tab) == "15"
        for label in ("6 months", "1 month", "12", "3"):
            _click_option(tab, label)
            _no_error_on_page(tab)
        # A heatmap cell moves the slider to its price change.
        fx = tab.locator(".st-key-crt-proc-chart-fx .js-plotly-plot").first
        fx.evaluate("e => e.scrollIntoView({block: 'center'})")  # not under the sticky bar
        tab.wait_for_timeout(300)
        box = fx.locator(".nsewdrag").first.bounding_box()
        tab.mouse.click(box["x"] + box["width"] * 0.5 / 9, box["y"] + box["height"] * 0.5)
        _wait_until_ready(tab)
        assert _slider_value(tab) == "-40"
        # A step link jumps to its section.
        tab.locator('a.crt-step[href="#crt-proc-record"]').click()
        tab.wait_for_timeout(800)
        top = tab.locator("#crt-proc-record").bounding_box()["y"]
        assert 0 <= top < 400, top
        # Record a purchase (price left empty: close of the day), then delete it.
        tab.locator(".st-key-crt_proc_f_qty input").fill("500")
        tab.locator(".st-key-crt_proc_f_note input").fill("Test buy")
        tab.get_by_role("button", name="Save decision").click()
        _wait_until_ready(tab)
        assert main.get_by_text("You recorded 1 purchase with 500 t").count() == 1
        grid = tab.locator('.st-key-crt_procurement_table [data-testid="stDataFrameResizable"]')
        grid.evaluate("e => e.scrollIntoView({block: 'center'})")
        tab.wait_for_timeout(500)
        g = grid.bounding_box()
        tab.mouse.click(g["x"] + 18, g["y"] + 35 + 17)  # checkbox of the first row
        _wait_until_ready(tab)
        tab.get_by_role("button", name="Delete selected (1)").click()
        tab.get_by_role("dialog").get_by_role("button", name="Delete", exact=True).click()
        _wait_until_ready(tab)
        assert main.get_by_text("No purchases recorded yet.").count() == 1
        _no_error_on_page(tab)
        assert errors == [], errors
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("width", [390, 768, 1280, 1920])
def test_procurement_page_fits_every_screen(compare_url, width):
    """Key figures with 50,000 t, steps (4 or 2 × 2) and heatmap stay inside the screen."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": width, "height": 1000})
        tab.goto(compare_url.rstrip("/") + "/procurement")  # sidebar stays closed on phones
        _wait_until_ready(tab)
        tab.locator(".st-key-crt-proc-chart-fx .js-plotly-plot").first.wait_for()
        _click_option(tab, "50,000")
        _no_error_on_page(tab)
        tab.wait_for_timeout(800)
        overflow = tab.evaluate(
            "() => [...document.querySelectorAll('[data-testid=\"stMain\"] *')]"
            ".filter(e => e.getBoundingClientRect().right > window.innerWidth + 1"
            " && e.offsetParent !== null && !e.closest('.js-plotly-plot')"
            " && !e.closest('[data-testid=\"stDataFrame\"]'))"
            ".map(e => e.className + ': ' + (e.innerText || '').slice(0, 40))")
        assert overflow == [], f"Elements run over the right edge at {width} px: {overflow}"
        steps = tab.locator(".crt-step")
        rows = {round(steps.nth(i).bounding_box()["y"]) for i in range(4)}
        assert len(rows) == (2 if width <= 700 else 1)
        browser.close()


# ---------- Model page (R5) ----------
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture(scope="module")
def real_url(tmp_path_factory):
    """The app on a copy of the shipped database: the model needs years of real data."""
    test_db = tmp_path_factory.mktemp("e2e_model") / "e2e.db"
    shutil.copy(APP_DIR / "data" / "cocoa.db", test_db)
    yield from _serve(test_db)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _open_model_page(tab) -> None:
    """Wait until the model has trained and the last chart is drawn."""
    tab.locator(".st-key-crt-box-model-test .js-plotly-plot").first.wait_for(timeout=90_000)
    _wait_until_ready(tab)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_model_page_settings_and_procurement_hint(real_url):
    """Period and currency change the page; the Procurement hint shows the same swing."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": 1280, "height": 900})
        tab.goto(real_url.rstrip("/") + "/model")
        _open_model_page(tab)
        _no_error_on_page(tab)
        swing = tab.locator(".crt-metric__value").first.inner_text()
        assert swing.startswith("±") and swing.endswith("%")
        assert "USD/t" in tab.locator(".crt-metric__value").nth(1).inner_text()
        _click_option(tab, "CHF")
        assert "CHF/t" in tab.locator(".crt-metric__value").nth(1).inner_text()
        _click_option(tab, "1Y")
        _no_error_on_page(tab)
        tab.get_by_role("link", name="Test").first.click()  # step link jumps to the section
        tab.locator('[data-testid="stSidebar"]').get_by_role(
            "link", name="Procurement", exact=True).click()
        tab.get_by_text("Model hint: price risk next month").wait_for(timeout=60_000)
        assert swing in tab.locator(".st-key-crt-box-proc-model").inner_text()
        _no_error_on_page(tab)
        browser.close()


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.mark.parametrize("width", [390, 1280])
def test_model_page_fits_every_screen(real_url, width):
    """Model page fits every screen."""
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        tab = browser.new_page(viewport={"width": width, "height": 1000})
        tab.goto(real_url.rstrip("/") + "/model")
        _open_model_page(tab)
        _no_error_on_page(tab)
        overflow = tab.evaluate(
            "() => [...document.querySelectorAll('[data-testid=\"stMain\"] *')]"
            ".filter(e => e.getBoundingClientRect().right > window.innerWidth + 1"
            " && e.offsetParent !== null && !e.closest('.js-plotly-plot'))"
            ".map(e => e.className + ': ' + (e.innerText || '').slice(0, 40))")
        assert overflow == [], f"Elements run over the right edge at {width} px: {overflow}"
        browser.close()
