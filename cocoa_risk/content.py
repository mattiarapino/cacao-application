"""All fixed texts of the Overview page (views/home.py), following mockup V37.

Content rule (team decision, 24.11.2026): numbers that come from the data (prices, rain,
El Niño, exchange rates) are NOT written here; the page computes them live. Fixed
statements carry their year and source, so they stay true later. Sources are cited
in APA 7 style: (Author, Year) in the text, full entries in SOURCES.

The texts live here so they can be changed without touching the page code.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from cocoa_risk import references

# ---------- Title area ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
HERO_KICKER: str = "Cocoa Price Risk Tool"
HERO_TITLE: str = "You can't control the cocoa price, but you can control when you buy"
HERO_TEXT: str = (
    "Up-to-date price, weather and climate data in one place, so every cocoa purchase rests "
    "on facts instead of gut feeling."
)
HERO_IMAGE_ALT: str = "Cocoa pod, one half opened to show the beans"

# Three cards under the title: label, headline, text (may contain <strong>).
TRIO: list[dict[str, str]] = [
    {
        "label": "The problem",
        "title": "Prices swing, supply is concentrated",
        "text": (
            "Cocoa prices have shown extreme volatility in recent years, and in 2022/23 more "
            "than half of the world's supply came from just two countries. A purchase at the "
            "wrong moment can cost millions."
        ),
    },
    {
        "label": "What we offer",
        "title": "All market drivers in one tool",
        "text": (
            "<strong>The Cocoa Price Risk Tool</strong> brings up-to-date price, weather "
            "and climate data together in one place and shows what an order costs before you "
            "place it."
        ),
    },
    {
        "label": "Who benefits",
        "title": "Built for chocolate makers",
        "text": "Companies that buy cocoa ahead of production, for example Lindt &amp; Sprüngli.",
    },
]

# ---------- Price chart ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
PRICE_TITLE: str = "Cocoa price since 2000"
PRICE_SUBTITLE: str = "ICE cocoa futures, USD per tonne"
# The calm years before the price shock; the sentence takes its range from the data.
CALM_FROM: int = 2000
CALM_TO: int = 2022
# Filled in by the page with values computed from the data.
PRICE_STORY: str = (
    "From {calm_from} to {calm_to} the monthly average price stayed between about "
    "{calm_low} and {calm_high} USD per tonne. Its highest close was {peak} USD on "
    "{peak_date}, and on {last_date} it stood at {last} USD. Moves like this make "
    "purchase planning very difficult."
)
PRICE_SOURCE: str = (
    "Source: Yahoo Finance (2026c). The two points are the monthly averages used in "
    "the calculation below."
)
NO_PRICE_DATA: str = "No price data yet. Open the Data page and update the data."

# ---------- What timing costs ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
# The two months that are compared, as "YYYY-MM" (before and at the peak of the shock).
TIMING_EARLY: str = "2023-01"
TIMING_LATE: str = "2024-12"
TIMING_TITLE: str = "What timing costs"
TIMING_TEXT: str = (
    "Same quantity, same quality. The only difference is when the order was placed. "
    "Enter your own volume to see what timing alone can cost."
)
QUANTITY_LABEL: str = "Quantity in tonnes"
QUANTITY_DEFAULT: int = 10_000
QUANTITY_MAX: int = 1_000_000
QUANTITY_PICKS: list[int] = [1_000, 10_000, 50_000]
QUANTITY_PICKS_LABEL: str = "Quick picks"
LEGEND_BASE: str = "{early} cost"
LEGEND_EXTRA: str = "Extra cost from buying later"
# Filled in by the page: {tonnes}, {early}, {late}, {factor}, {extra}.
TIMING_RESULT: str = (
    "One block equals the cost of {tonnes} t in {early}. In {late} the same cocoa cost "
    "{factor} blocks, so <strong>{extra} more</strong>."
)
TIMING_NOTE: str = (
    "Monthly average cocoa price (Yahoo Finance, 2026c) times the monthly average "
    "CHF per USD (Board of Governors of the Federal Reserve System, 2026a)."
)
ZERO_QUANTITY: str = "Enter a quantity above 0 tonnes to see the cost."
NO_TIMING_DATA: str = "The prices or exchange rates for these months are not in the database yet."

# ---------- Problem and solution ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
PROBLEM_LABEL: str = "The problem"
PROBLEM_TITLE: str = "Buying cocoa has become a gamble"
# The first point is computed from the data.
PROBLEM_PRICE_LEAD: str = "The price exploded."
PROBLEM_PRICE_TEXT: str = (
    "Between {early} and {late} the monthly average rose from about {usd_early} to "
    "{usd_late} USD per tonne."
)
# Fixed facts with year and source.
PROBLEM_FACTS: list[dict[str, str]] = [
    {
        "figure": "−27 %",
        "lead": "Supply hangs on two countries.",
        "text": (
            "Côte d'Ivoire and Ghana grew more than half of the world's cocoa in 2022/23. "
            "In 2023/24 their harvest fell by 27 % in a single season (International Cocoa "
            "Organization, 2025). That is when the price exploded."
        ),
    },
    {
        "figure": "−7.5 %",
        "lead": "Customers feel it.",
        "text": (
            "In the first half of 2026 Lindt raised prices by 11.8 %, and volume fell by "
            "7.5 % (Lindt &amp; Sprüngli, 2026)."
        ),
    },
]
# Only sources that are not already cited in the text of the block (team rule: each
# source once per block).
PROBLEM_SOURCES: str = "Source: Yahoo Finance (2026c)"

SOLUTION_LABEL: str = "Our solution"
SOLUTION_TITLE: str = "From guesswork to an informed purchase"
# "page" is the page file; the link appears as soon as the page is in config.NAV_ITEMS.
SOLUTION_POINTS: list[dict[str, str]] = [
    {
        "icon": "icon_market.svg",
        "lead": "One view of the market.",
        "text": "Price, rainfall, El Niño and exchange rates in one place, updated with one click.",
        "page": "views/price.py",
        "link": "Price",
    },
    {
        "icon": "icon_supply.svg",
        "lead": "Early warning on supply.",
        "text": "See dry seasons and El Niño in the growing regions before they reach the price.",
        "page": "views/supply.py",
        "link": "Supply & climate",
    },
    {
        "icon": "icon_cost.svg",
        "lead": "Know the cost before you buy.",
        "text": (
            "Calculate what an order costs if the price rises or falls, and keep a record "
            "of your decisions."
        ),
        "page": "views/procurement.py",
        "link": "Procurement",
    },
    {
        "icon": "icon_forecast.svg",
        "lead": "Own machine learning model.",
        "text": (
            "A random forest forecasts how strongly the price may swing next month, "
            "checked against simple rules."
        ),
        "page": "views/model.py",
        "link": "Risk forecast",
    },
]
COMING_SOON: str = "page coming soon"

# ---------- The market today ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
MARKET_TITLE: str = "The market today"
MARKET_TEXT: str = (
    "Latest available values from price, weather and climate data. Rain below normal "
    "in the growing regions is an early warning for a smaller harvest and higher prices."
)
MARKET_PRICE_LABEL: str = "Cocoa price"
MARKET_RAIN_LABEL: str = "Rain vs. normal, {country}"
MARKET_RAIN_NOTE: str = "last 30 days vs. 1991–2020"
MARKET_SPARK_ALT: str = "Rain vs. normal at the end of each of the last 12 months"
MARKET_ENSO_LABEL: str = "El Niño index (RONI)"
MARKET_NO_DATA: str = "no data yet"
PRICE_PAGE: str = "views/price.py"
PRICE_LINK: str = "Price"
SUPPLY_PAGE: str = "views/supply.py"
SUPPLY_LINK: str = "Supply & climate"

# ---------- Closing ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
CLOSE_TITLE: str = "Cocoa prices will stay volatile<br>Your purchase doesn't have to be a gamble"
CLOSE_TEXT: str = (
    "The Cocoa Price Risk Tool puts market, weather and climate data side by side, so "
    "every cocoa purchase rests on facts instead of gut feeling. Timing becomes a "
    "decision you can justify."
)
CLOSE_LINKS: list[dict[str, str]] = [
    {"label": "Explore the price", "page": "views/price.py"},
    {"label": "Plan a purchase", "page": "views/procurement.py"},
]
LIMITS: str = (
    "Decision aid, not a guarantee. The app shows data and scenarios; it does not predict "
    "the price direction. Its model only estimates how much the price may move."
)

# ---------- Sources (APA 7, alphabetical) ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
SOURCES_TITLE: str = "Sources"
DATA_PAGE: str = "views/data.py"
DATA_PAGE_LINK: str = "All data sets, their update status and the CSV export"
# "{retrieved}" is replaced with the date of the last successful data update.
# Italics in APA 7 are written with *...* (Markdown).
SOURCES: list[str] = [references.entry(k) for k in (
    "fred_dexszus", "era5", "icco_2025", "imf_cocoa", "lindt_2026", "noaa_roni", "yahoo_ccf",
    "open_meteo")]
