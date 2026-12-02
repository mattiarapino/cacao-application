"""Fixed texts of the Supply & climate page (views/supply.py), in English like the whole app.

Rule: no "today" or "last year" in fixed sentences; dates are absolute and every
number that comes from the data is filled in live. Fixed facts come from
cocoa_risk/facts.py, sources from cocoa_risk/references.py (APA 7).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from cocoa_risk import facts

PAGE: str = "views/supply.py"

# ---------- Head ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KICKER: str = "Supply & climate"
TITLE: str = "Will West Africa deliver the next harvest?"
INTRO: str = (
    "Cocoa grows in a narrow belt of rainforest. Rain, heat and El Niño decide how many pods "
    "ripen, months before the beans reach the market."
)

# ---------- Settings ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
COUNTRIES: dict[str, str] = {"CIV": "Côte d'Ivoire", "GHA": "Ghana", "both": "Both"}
COUNTRY_NAMES: dict[str, str] = {"CIV": "Côte d'Ivoire", "GHA": "Ghana",
                                 "both": "Côte d'Ivoire and Ghana"}
VARIABLES: dict[str, str] = {"rain": "Rain", "temperature": "Temperature"}
PERIODS: list[str] = ["1Y", "5Y", "10Y", "ALL"]
PERIOD_LABELS: dict[str, str] = {"ALL": "Since 2000"}
DEFAULT_PERIOD: str = "1Y"  # used when the shared period (e.g. 1M) is not offered here
NO_WEATHER: str = "There is no weather data yet. Load it with “Update data” on the Data page."

# ---------- Where the cocoa grows ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
GEO_TITLE: str = "Where the cocoa grows"
GEO_TEXT: str = (
    f"In 2022/23, {facts.SHARE_TEXT} of the world's cocoa came from two neighbouring "
    "countries on the Gulf of Guinea. Bad weather there hits the whole market at once."
)
FACT_SHARE: str = "Share of world cocoa"
FACT_SHARE_NOTE: str = "Côte d'Ivoire and Ghana, {season}. Calculated from {source}"
FACT_DROP: str = "Harvest 2023/24"
FACT_DROP_NOTE: str = "Côte d'Ivoire and Ghana, {a:.2f} → {b:.2f} million tonnes. Calculated from {source}"
FACT_CROP: str = "Main crop, Côte d'Ivoire"
FACT_CROP_NOTE: str = "Mid-crop {mid} ({source})"
AFRICA_TITLE: str = "Africa"
AFRICA_LEGEND: str = "Côte d'Ivoire and Ghana; the box marks the map in the middle."
POINTS_TITLE: str = "6 weather points"  # short, so it fits the narrower box
POINTS_LEGEND: list[tuple[str, str]] = [
    ("dry", "less rain than normal (last 30 days)"),
    ("wet", "more rain than normal"),
    ("port", "export port"),
]
POINTS_HINT: str = "Click a point to highlight it in the table."
# Main cocoa export ports (approximate position of the port).
PORTS: list[dict] = [
    {"name": "Abidjan", "lat": 5.30, "lon": -4.01},
    {"name": "Takoradi", "lat": 4.90, "lon": -1.76},
    {"name": "Tema", "lat": 5.63, "lon": 0.02},
]
# Label position of each weather point, so that no names overlap.
POINT_LABEL_POS: dict[str, str] = {
    "civ_daloa": "right", "civ_soubre": "right", "civ_sanpedro": "right",
    "gha_kumasi": "right", "gha_sefwi": "below", "gha_goaso": "above",
}
SHARE_TITLE: str = "Share of world production"
SHARE_SEASONS: list[str] = list(facts.ICCO_PRODUCTION)
SHARE_TEXT: str = (
    "of the world's cocoa came from two countries in {season}: {both:.2f} of {world:.2f} million "
    "tonnes. One poor season there moves the whole market."
)
SHARE_NOTE: str = (
    "Calculated from {source}, table “Production of cocoa beans”, figures for {season}{status}."
)
TABLE_EXTRA: str = (
    "ERA5 reanalysis at the coordinates shown, compared with the same 30 days in 1991–2020. "
    "Outlines simplified."
)

# ---------- Conditions ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
COND_TITLE: str = "Conditions in the last 30 days"
COND_TEXT: str = (
    "Latest values for {country}, compared with the same 30 days in the WMO normal period "
    "1991–2020."
)
COND_RAIN: str = "Rain vs. normal"
COND_TEMP: str = "Temperature vs. normal"
COND_ENSO: str = "El Niño index (RONI)"
COND_RAIN_NOTE: str = "{value:,.0f} mm, normal {norm:,.0f} mm · 30 days to {day}"
COND_TEMP_NOTE: str = "{value:.1f} °C average · 30 days to {day}"
COND_ENSO_NOTE: str = "season {season} {year}, published about one month after the season ends"
COND_EXTRA: str = "ERA5 reanalysis, mean of 3 locations per country."

# ---------- Chart 2 ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
MAIN_TITLE: str = "Price and weather on one time axis"
MAIN_TEXT: str = "Cocoa price above, {variable} in {country} below, from {start} to {end}."
LAYER_ENSO: str = "El Niño phases"
LAYER_EXTREMES: str = "Mark extremes"
LAYERS: list[str] = [LAYER_ENSO, LAYER_EXTREMES]
MAIN_LIMIT: str = (
    "Weather acts with a delay of months. A dry month does not move the price on the same day."
)
MAIN_EXTRA: str = (
    "Monthly {how} of 3 locations per country against the same month in 1991–2020; "
    "the newest month up to its last day with data. El Niño ≥ +0.5, La Niña ≤ −0.5."
)

# ---------- Season ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
SEASON_TITLE: dict[str, str] = {"rain": "Rain since 1 January against the normal range",
                                "temperature": "Temperature this year against the normal range"}
SEASON_TEXT: dict[str, str] = {
    "rain": "Total rain since 1 January in {country}. Below the band means a dry year.",
    "temperature": "7-day mean temperature in {country}. Above the band means a hot spell.",
}
COMPARE_LABEL: str = "Compare with"
COMPARE_NONE: str = "None"
COMPARE_DEFAULT: int = 2023  # the season of the poor harvest
SEASON_EXTRA: str = "Daily values since 1991. Normal range = 10th to 90th percentile of 1991–2020."

# ---------- El Niño ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
ENSO_TITLE: str = "El Niño index"
ENSO_TEXT: str = (
    "Sea temperatures in the tropical Pacific that shift rainfall patterns around the world. In November "
    f"2026, Côte d'Ivoire's national weather agency warned that El Niño could cut the "
    f"{facts.ENSO_WARNING_2026_27.period} cocoa harvest by {facts.ENSO_WARNING_2026_27.text}."
)
ENSO_EXTRA: str = "3-month seasons, published about one month after the season ends."

# ---------- Heatmap ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
HEAT_TITLE: dict[str, str] = {"rain": "Rain vs. normal, every month since 2000",
                              "temperature": "Temperature vs. normal, every month since 2000"}
HEAT_TEXT: str = (
    "{country}. Each row is one year since 2000, regardless of the period you selected; darker "
    "cells are further from normal."
)
HEAT_VALUES: str = "Show values"
HEAT_EXTRA: str = "Each cell compares one month with the same month in 1991–2020."

# ---------- Limits ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
LIMITS_TITLE: str = "How to read this page"
LIMITS_TEXT: str = "Weather explains supply, not the daily price. Keep these limits in mind."
LIMITS: list[tuple[str, str]] = [
    ("Model data, not stations",
     "Values come from the ERA5 reanalysis, a weather model fed with observations. Single days "
     "can differ from local measurements."),
    ("Weather acts with delay",
     "Rain in the rainy season decides the harvest months later. A dry month today does not "
     "move the price tomorrow."),
    ("Weather is one driver",
     "Disease, farmgate prices, smuggling and speculation also shape supply and price. The "
     "page shows data, not a forecast."),
]
DATA_PAGE: str = "views/data.py"
DATA_LINK: str = "All sources and limits"
