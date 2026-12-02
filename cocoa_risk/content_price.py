"""Fixed texts of the Price page (views/price.py), in English like the whole app.

Rule: no "today" or "last year" in fixed sentences; dates are absolute and every
number that comes from the data is filled in live. Fixed facts come from
cocoa_risk/facts.py, sources from cocoa_risk/references.py (APA 7).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from cocoa_risk import facts

PAGE: str = "views/price.py"

# ---------- Head ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KICKER: str = "Price"
TITLE: str = "How the cocoa price moved, and whether the data holds up"
INTRO: str = (
    "Explore the futures price over any period, see what drove the big moves, and check it "
    "against an independent second source."
)

# ---------- Settings ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
PERIODS: list[str] = ["1M", "6M", "1Y", "5Y", "ALL", "CUSTOM"]
DEFAULT_PERIOD: str = "5Y"
CURRENCIES: list[str] = ["USD", "CHF"]
SCALES: list[str] = ["Linear", "Log"]
LAYER_EVENTS: str = "Events"
LAYER_ROLLS: str = "Contract rolls"
LAYER_BUYS: str = "My purchases"
LAYERS: list[str] = [LAYER_EVENTS, LAYER_ROLLS, LAYER_BUYS]
CUSTOM_FROM: str = "From"
CUSTOM_TO: str = "To"
CUSTOM_ORDER: str = "The start date must be before the end date. Showing the last 5 years instead."
NO_DATA: str = "No price data for this period. Choose a longer period."
NO_DATA_AT_ALL: str = "There is no price data yet. Load it with “Update data” on the Data page."

# ---------- Key figures ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KPI_LAST: str = "Last close"
KPI_CHANGE: str = "Change over {period}"
KPI_HIGH: str = "Highest close in period"
KPI_LOW: str = "Lowest close in period"
PERIOD_NAMES: dict[str, str] = {"1M": "1 month", "6M": "6 months", "1Y": "1 year",
                                "5Y": "5 years", "ALL": "all data", "CUSTOM": "period"}

# ---------- Chart 1: price ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
PRICE_TITLE: str = "Cocoa price, {start} to {end} ({unit})"
PRICE_TEXT: str = (
    "Daily closing price of the ICE cocoa futures contract. Hover for the exact values, "
    "numbered marks show key events."
)
PRICE_EXTRA_CHF: str = "CHF prices use the USD/CHF rate of the same day."
PRICE_EXTRA_BUYS: str = "Purchases: your own entries on the Procurement page."
ROLL_HOVER: str = "Contract roll. The next contract takes over, part of this jump is technical."
ROLL_NOTE: str = "Jumps at contract rolls are marked with a dashed vertical line. They are not market moves."
AVG_LABEL: str = "My average"

# ---------- Events ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
# Computed events (always up to date).
EVENT_HIGH: str = "Highest close in the chosen period."
EVENT_LOW: str = "Lowest close in the chosen period."
EVENT_FOUND: str = "Found in the data, updates with every refresh"
# Fixed events with date and source (checked on 26.11.2026). A season event is
# placed on the first day of the crop year (1 October), when the season starts.
FIXED_EVENTS: list[dict[str, str]] = [
    {
        "date": "2016-10-01",
        "text": (f"Season {facts.CIV_ARRIVALS_2016_17.period}: port arrivals in Côte d'Ivoire "
                 f"reach {facts.CIV_ARRIVALS_2016_17.text}, up almost 30\u00a0%."),
        "source": facts.CIV_ARRIVALS_2016_17.source,
    },
    {
        "date": "2023-10-01",
        "text": (f"Season {facts.HARVEST_DROP_CIV_GHA.period}: the harvest of Côte d'Ivoire and "
                 f"Ghana falls by {facts.HARVEST_DROP_CIV_GHA.text} in a single season."),
        "source": facts.HARVEST_DROP_CIV_GHA.source,
    },
    {
        "date": "2024-10-01",
        "text": (f"Côte d'Ivoire raises the farmgate price by 20\u00a0% to "
                 f"{facts.CIV_FARMGATE_2024_25.text} for the "
                 f"{facts.CIV_FARMGATE_2024_25.period}."),
        "source": facts.CIV_FARMGATE_2024_25.source,
    },
]
EVENTS_HEAD: tuple[str, str, str, str] = ("#", "Date", "What happened", "Price")
EVENTS_SOURCES: str = (
    "Highest and lowest close are found in the data for the chosen period. Season events are "
    "placed on 1 October, the start of the crop year."
)
NO_EVENTS: str = "No marked events in this period."

# ---------- Purchases ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
BUYS_LABEL: str = "Your purchases in this period"
BUYS_AVG: str = "Average purchase price"
BUYS_TODAY: str = "Price today"
BUYS_DIFF: str = "Today vs. your average"
BUYS_CHEAPER: str = "Cocoa is cheaper now than you paid on average."
BUYS_DEARER: str = "Cocoa is more expensive now than you paid on average."
BUYS_WEIGHTED: str = "weighted by quantity"
NO_BUYS: str = "No purchases recorded in this period."
PROCUREMENT_PAGE: str = "views/procurement.py"
PROCUREMENT_LINK: str = "Record a purchase on Procurement"

# ---------- Volatility ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
VOL_TITLE: str = "How much the price moves"
VOL_TEXT: str = (
    "Annualised volatility over the last 30 trading days. The higher the line, the "
    "more a purchase date matters."
)
VOL_EXTRA: str = (
    "Calculated from CC=F daily closes in USD: standard deviation of daily log returns over "
    "30 trading days × √252. Returns on contract-roll days are left out. Median over all "
    "data since {first_year}."
)
VOL_MEDIAN: str = "Median"
VOL_NO_DATA: str = "Not enough trading days for a 30-day volatility in this period."

# ---------- Heatmap ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
HEAT_TITLE: str = "Month by month"
HEAT_TEXT: str = (
    "Change of the monthly mean price against the month before. Dark cells are months when "
    "buying got much more expensive, green cells months when it got cheaper."
)
HEAT_VIEWS: dict[str, str] = {"change": "Change vs. month before", "level": "Price level"}
HEAT_CAPTION: str = "Calendar years {first}–{last}, in {unit}{what}"
HEAT_EXTENDED: str = " (period extended to at least 5 years)"
HEAT_EXTRA: str = (
    "Calculated from CC=F monthly means of daily closes. Row “Avg” = mean change of that "
    "calendar month over the years shown. {partial}"
)
HEAT_PARTIAL: str = "{month} so far."
HEAT_LIMIT: str = (
    "Averages over {n} years. Differences between months are small compared with the "
    "spread between years."
)

# ---------- Cross-check ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
XC_TITLE: str = "Cross-check with a second source"
XC_TEXT: str = (
    "The futures price is compared month by month with the IMF cocoa price. Small "
    "differences show that the futures data is consistent with an independent source."
)
XC_MEAN: str = "Mean difference since {since}"
XC_MEAN_NOTE: str = "absolute, monthly means · {within} of {months} months within ±10\u00a0%"
XC_LARGEST: str = "Largest difference in period"
XC_LATEST: str = "Latest month"
XC_LATEST_NOTE: str = "{month}, IMF published about 35 days later"
XC_LINES: str = "Monthly price, two sources"
XC_MONTHS: str = "{n} months shown"
XC_DIFF: str = "Difference, CC=F vs. IMF"
XC_CCF: str = "Cocoa futures CC=F, monthly mean"
XC_IMF: str = "IMF cocoa price (PCOCOUSDM)"
XC_EXTRA: str = "Difference = (CC=F − IMF) / IMF. Bars beyond ±10 % are dark."
XC_TABLE: str = "Show the data as a table"
XC_DOWNLOAD: str = "Download CSV"
XC_FILE: str = "cocoa_crosscheck_{day}.csv"
XC_NO_DATA: str = "No IMF values for this period yet."
XC_WHY: str = (
    "<strong>Why the two sources can differ.</strong> CC=F is the price of the contract that "
    "expires next, the IMF price is a monthly average of several markets and delivery dates. "
    "In a normal market both are close. In 2024 and 2025 buyers paid a lot more for cocoa "
    "delivered soon than for cocoa delivered later, so the next contract traded far above "
    "the average."
)

# ---------- Bottom ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
DATA_PAGE: str = "views/data.py"
DATA_LINK: str = "All sources and limits"
