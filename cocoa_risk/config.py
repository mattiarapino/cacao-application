"""Central settings of the app: title, subtitle, colour palette, navigation and paths.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import os
from pathlib import Path

# Project root, so files are found no matter from which folder the app is started.
BASE_DIR: Path = Path(__file__).resolve().parent.parent
ASSETS_DIR: Path = BASE_DIR / "assets"
CSS_FILE: Path = ASSETS_DIR / "style.css"

APP_TITLE: str = "Cocoa Price Risk Tool"
APP_SUBTITLE: str = "Market data for cocoa purchasing decisions"

# Colour palette (team decision, 24.11.2026, strict): only these colours, white is the main
# colour and the others are accents. The same values are used in assets/style.css,
# .streamlit/config.toml and the Plotly charts; keep all of them in sync.
PALETTE: dict[str, str] = {
    "white": "#FFFFFF",   # page background
    "areia": "#EDEBE4",   # sidebar, footer, light surfaces
    "bege": "#BAB5A0",    # lines, borders, secondary marks
    "verde": "#353524",   # secondary text, weather, "solution" accents
    "vinho": "#2E1515",   # text, header, price line, primary buttons
    "black": "#000000",   # only sparingly
}
# Time zone for dates shown to the user ("Data as of").
LOCAL_TZ: str = "Europe/Zurich"

# Colour roles of all Plotly charts (base plan 7.2), taken from the palette only.
CHART_COLORS: dict[str, str] = {
    "main": PALETTE["vinho"],      # cocoa price, the main series on every page
    "second": PALETTE["verde"],    # second series, purchases, medians
    "minor": PALETTE["bege"],      # bands, minor marks, contract rolls
    "grid": PALETTE["areia"],      # grid lines and light surfaces
    "paper": PALETTE["white"],     # chart background
}
# Extra colours approved for the comparison lines on the Compare page only
# (team decision, 25.11.2026, option B). A test makes sure no other page uses them.
COMPARE_COLORS: tuple[str, ...] = ("#2B6F9E", "#A04A6A", "#4F8A4A")
# Line style per place, so a line is not told apart by its colour alone.
COMPARE_DASHES: tuple[str, ...] = ("solid", "dash", "dot")
# The 14 series that can be compared with cocoa, by category (Compare page, R3-S9).
COMPARE_CATEGORIES: dict[str, tuple[str, ...]] = {
    "Weather & climate": ("rain_CIV", "rain_GHA", "roni"),
    "Currencies": ("fx_chf_per_usd", "fx_usd_per_eur", "fx_usd_per_gbp"),
    "Commodities": ("brent", "sugar", "coffee", "palm_oil"),
    "Shares": ("lindt", "barry_callebaut"),
    "Market": ("cftc_net_noncomm", "gscpi"),
}
COMPARE_IDS: tuple[str, ...] = ("cocoa_close",) + tuple(
    sid for ids in COMPARE_CATEGORIES.values() for sid in ids)
# Series that can be zero or negative: they cannot be indexed to 100 and are shown
# on their own scale; their monthly change is a difference, not a percentage.
COMPARE_CROSSES_ZERO: tuple[str, ...] = ("rain_CIV", "rain_GHA", "roni", "cftc_net_noncomm",
                                         "gscpi")

# Pages in the sidebar, in the order of the base plan (decision E1):
# Home, Price, Supply & climate, Compare, Model, Procurement, Data.
# A page is added here only when it is finished and tested. The first entry is
# the default page.
NAV_ITEMS: list[dict[str, str]] = [
    {"file": "views/home.py", "title": "Home", "icon": ":material/home:"},
    {"file": "views/price.py", "title": "Price", "icon": ":material/show_chart:",
     "url_path": "price"},
    {"file": "views/supply.py", "title": "Supply & climate", "icon": ":material/water_drop:",
     "url_path": "supply"},
    {"file": "views/compare.py", "title": "Compare", "icon": ":material/compare_arrows:",
     "url_path": "compare"},
    {"file": "views/model.py", "title": "Risk forecast", "icon": ":material/model_training:",
     "url_path": "model"},
    {"file": "views/procurement.py", "title": "Procurement", "icon": ":material/shopping_cart:",
     "url_path": "procurement"},
    {"file": "views/data.py", "title": "Data", "icon": ":material/database:", "url_path": "data"},
]

# ---------- Data layer (R2) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; checked in test_foundation.py + test_consistency.py
# The SQLite database with all data. It is part of the submission, so the app
# also runs without internet.
DATA_DIR: Path = BASE_DIR / "data"
# The click test (tests/test_e2e.py) points the app to a small test database
# with the environment variable CRT_DB_PATH, so the real data is never touched.
DB_PATH: Path = Path(os.environ.get("CRT_DB_PATH", DATA_DIR / "cocoa.db"))

# Seconds to wait for an API before the source counts as failed.
HTTP_TIMEOUT: int = 30
# An update reloads the last days again, because some sources correct them later.
UPDATE_OVERLAP_DAYS: int = 7
# After this many days without an update, the app shows the "data is old" notice.
STALE_AFTER_DAYS: int = 1

# Weather locations in the main cocoa regions (decision D5, 24.11.2026).
# Values are ERA5 reanalysis from Open-Meteo, not weather stations.
WEATHER_POINTS: list[dict] = [
    {"point_id": "civ_soubre", "name": "Soubré", "country": "CIV", "lat": 5.79, "lon": -6.61},
    {"point_id": "civ_daloa", "name": "Daloa", "country": "CIV", "lat": 6.88, "lon": -6.45},
    {"point_id": "civ_sanpedro", "name": "San-Pédro", "country": "CIV", "lat": 4.75, "lon": -6.64},
    {"point_id": "gha_kumasi", "name": "Kumasi", "country": "GHA", "lat": 6.69, "lon": -1.62},
    {"point_id": "gha_sefwi", "name": "Sefwi Wiawso", "country": "GHA", "lat": 6.21, "lon": -2.49},
    {"point_id": "gha_goaso", "name": "Goaso", "country": "GHA", "lat": 6.80, "lon": -2.52},
]
# Reference period for the "normal" weather of each calendar day (decision D4, WMO standard).
NORM_START: str = "1991-01-01"
NORM_END: str = "2020-12-31"
