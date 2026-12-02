"""Catalog of every data series in the app (R2-S7, R2-S8, R3-S9).

One entry per series: where it comes from, its unit, how often it is published and
where it is stored. The data overview on the Data page, the Compare page and the
update all read this list. A further FRED or yfinance series only needs one more
entry here: no new code and no new table.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from dataclasses import dataclass


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_cftc.py
@dataclass(frozen=True)
class Series:
    """Description of one data series.

    Attributes:
        series_id: Short unique name used in the database, e.g. "fx_chf_per_usd".
        name: Display name in the app (English, like the rest of the app).
        unit: Unit of the stored value, e.g. "USD/t".
        provider: Which loader fetches it: "yahoo", "fred", "open_meteo", "noaa",
            "cftc" or "gscpi".
        remote_id: The ID at the provider (ticker, FRED series ID, ...).
        source_url: Link for the sources list (R1-S3).
        frequency: "B" trading day, "D" calendar day, "W" week, "M" month.
        category: Group shown in the app, e.g. "Price", "Weather", "FX".
        table: Database table that holds the values.
        reason: Why the series is in the app (R2-S8).
        start: First date that is loaded on the initial build (YYYY-MM-DD).
        publication_lag_days: How many days after the period the value is published.
            Used for the freshness status and the limits text on the Data page.
    """

    series_id: str
    name: str
    unit: str
    provider: str
    remote_id: str
    source_url: str
    frequency: str
    category: str
    table: str
    reason: str
    start: str = "2000-01-01"
    publication_lag_days: int = 0


# GenAI: generated (Claude) from team spec; team-reviewed; checked in test_foundation.py + test_consistency.py
FRED_URL = "https://fred.stlouisfed.org/series/"
YAHOO_URL = "https://finance.yahoo.com/quote/"

SERIES: list[Series] = [
    # ---------- Core: cocoa price (own table "prices") ----------
    Series("cocoa_close", "Cocoa futures (CC=F)", "USD/t", "yahoo", "CC=F",
           YAHOO_URL + "CC=F", "B", "Price", "prices",
           "Main series of the app: price of the ICE cocoa futures contract."),
    # ---------- Core: weather (own table "weather_daily", 6 points) ----------
    Series("weather", "Weather at 6 cocoa locations", "mm, °C, m³/m³", "open_meteo",
           "precipitation_sum,temperature_2m_mean,soil_moisture_0_to_7cm_mean",
           "https://open-meteo.com/en/docs/historical-weather-api", "D", "Weather",
           "weather_daily",
           "Rain in Côte d'Ivoire and Ghana drives the harvest (about half of world supply, ICCO 2025).",
           start="1991-01-01"),
    # ---------- Core: El Niño (own table "enso") ----------
    Series("roni", "El Niño index (RONI)", "°C anomaly", "noaa", "RONI",
           "https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt", "M", "Climate",
           "enso", "El Niño years bring dry weather to West Africa and lower harvests.",
           start="1950-01-01", publication_lag_days=35),
    # ---------- Core: FRED (table "series_values") ----------
    Series("imf_cocoa", "IMF cocoa price", "USD/t", "fred", "PCOCOUSDM",
           FRED_URL + "PCOCOUSDM", "M", "Price", "series_values",
           "Independent monthly price used to cross-check CC=F.",
           start="1992-01-01", publication_lag_days=35),
    Series("fx_chf_per_usd", "USD/CHF", "CHF per USD", "fred", "DEXSZUS",
           FRED_URL + "DEXSZUS", "B", "FX", "series_values",
           "Lindt pays in CHF, cocoa is quoted in USD.", publication_lag_days=7),
    # ---------- Additional series (R2-S8) ----------
    Series("brent", "Brent crude oil", "USD/barrel", "fred", "DCOILBRENTEU",
           FRED_URL + "DCOILBRENTEU", "B", "Fuel", "series_values",
           "Fuel and transport costs along the supply chain.", publication_lag_days=7),
    Series("sugar", "Sugar", "US cents/lb", "fred", "PSUGAISAUSDM",
           FRED_URL + "PSUGAISAUSDM", "M", "Commodity", "series_values",
           "Second main ingredient of chocolate.", publication_lag_days=35),
    Series("coffee", "Coffee (Arabica)", "US cents/lb", "fred", "PCOFFOTMUSDM",
           FRED_URL + "PCOFFOTMUSDM", "M", "Commodity", "series_values",
           "Tropical crop grown in similar regions; shows if moves are cocoa-specific.",
           publication_lag_days=35),
    Series("palm_oil", "Palm oil", "USD/t", "fred", "PPOILUSDM",
           FRED_URL + "PPOILUSDM", "M", "Commodity", "series_values",
           "West African crop and fat substitute in confectionery.", publication_lag_days=35),
    Series("fx_usd_per_eur", "EUR/USD", "USD per EUR", "fred", "DEXUSEU",
           FRED_URL + "DEXUSEU", "B", "FX", "series_values",
           "The West African CFA franc is pegged to the euro.", publication_lag_days=7),
    Series("fx_usd_per_gbp", "GBP/USD", "USD per GBP", "fred", "DEXUSUK",
           FRED_URL + "DEXUSUK", "B", "FX", "series_values",
           "London cocoa futures trade in GBP.", publication_lag_days=7),
    Series("lindt", "Lindt & Sprüngli share", "CHF", "yahoo", "LISN.SW",
           YAHOO_URL + "LISN.SW", "B", "Equity", "series_values",
           "Shows how the market rates cocoa costs for Lindt."),
    Series("barry_callebaut", "Barry Callebaut share", "CHF", "yahoo", "BARN.SW",
           YAHOO_URL + "BARN.SW", "B", "Equity", "series_values",
           "World's largest cocoa processor and supplier to chocolate makers."),
    # ---------- Round 2 ----------
    Series("cftc_net_noncomm", "Cocoa: net position of funds (CFTC)", "contracts", "cftc",
           "073732", "https://publicreporting.cftc.gov/resource/6dca-aqww", "W", "Market",
           "series_values", "Speculative positioning can amplify short-term price moves.",
           start="2010-01-01", publication_lag_days=3),
    Series("gscpi", "Global supply chain pressure (GSCPI)", "std. dev.", "gscpi", "GSCPI",
           "https://www.newyorkfed.org/research/policy/gscpi", "M", "Logistics",
           "series_values", "Logistics costs and delays in global shipping.",
           start="1998-01-01", publication_lag_days=7),
]

SERIES_BY_ID: dict[str, Series] = {s.series_id: s for s in SERIES}

# Readable names of the providers for the app (the catalog uses short code names).
PROVIDER_NAMES: dict[str, str] = {
    "yahoo": "Yahoo Finance", "fred": "FRED", "open_meteo": "Open-Meteo",
    "noaa": "NOAA CPC", "cftc": "CFTC", "gscpi": "New York Fed",
}

# How each provider is read (pipeline on the Data page).
PROVIDER_ACCESS: dict[str, str] = {
    "yahoo": "yfinance package", "fred": "CSV download", "open_meteo": "JSON API, 6 locations",
    "noaa": "Text file", "cftc": "Socrata API", "gscpi": "Excel file",
}

# Which pages read each series (url_path of config.NAV_ITEMS, "home" for the Overview).
# The Data page lists all of them and is not counted. A page missing from the
# navigation would be shown in grey on the Data page.
SERIES_PAGES: dict[str, tuple[str, ...]] = {
    "cocoa_close": ("home", "price", "supply", "compare", "model", "procurement"),
    "weather": ("home", "supply", "compare", "model", "procurement"),
    "roni": ("home", "supply", "compare", "model", "procurement"),
    "imf_cocoa": ("price",),
    "fx_chf_per_usd": ("home", "price", "compare", "model", "procurement"),
    "brent": ("compare",), "sugar": ("compare",), "coffee": ("compare",),
    "palm_oil": ("compare",), "fx_usd_per_eur": ("compare",), "fx_usd_per_gbp": ("compare",),
    "lindt": ("compare",), "barry_callebaut": ("compare",), "cftc_net_noncomm": ("compare", "model"),
    "gscpi": ("compare", "model"),
}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_cftc.py
def by_provider(provider: str) -> list[Series]:
    """Return all series that a given loader fetches.

    Args:
        provider: Loader name, e.g. "fred".

    Returns:
        The matching catalog entries, in catalog order.
    """
    return [s for s in SERIES if s.provider == provider]
