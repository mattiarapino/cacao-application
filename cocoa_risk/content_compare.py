"""Fixed texts of the Compare page (views/compare.py), in English like the whole app.

Rule: no "today" or "last year" in fixed sentences; dates are absolute and every
number that comes from the data is filled in live. Sources from
cocoa_risk/references.py (APA 7).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from cocoa_risk import catalog

PAGE: str = "views/compare.py"

# ---------- Head ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KICKER: str = "Compare"
TITLE: str = "What moves with cocoa?"
INTRO: str = (
    "Put cocoa next to currencies, other commodities, shares, weather and market data. See "
    "which of them move together with the cocoa price, and which do not."
)

# ---------- The series ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
_CAT = catalog.SERIES_BY_ID


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def _info(sid: str, short: str, unit: str, refs: tuple[str, ...], name: str | None = None) -> dict:
    """Display info of one series; the long name comes from the catalog unless given."""
    return {"name": name or _CAT[sid].name, "short": short, "unit": unit, "refs": refs}


# name: full name; short: label of the pick button; unit: unit of the absolute value;
# refs: keys in references.py.
SERIES: dict[str, dict] = {
    "cocoa_close": _info("cocoa_close", "Cocoa", "USD/t", ("yahoo_ccf",), "Cocoa futures"),
    "rain_CIV": _info("weather", "Rain CI", "mm vs. normal", ("open_meteo",),
                      "Rain Côte d'Ivoire"),
    "rain_GHA": _info("weather", "Rain GH", "mm vs. normal", ("open_meteo",), "Rain Ghana"),
    "roni": _info("roni", "El Niño", "°C anomaly", ("noaa_roni",)),
    "fx_chf_per_usd": _info("fx_chf_per_usd", "USD/CHF", "CHF per USD", ("fred_dexszus",)),
    "fx_usd_per_eur": _info("fx_usd_per_eur", "EUR/USD", "USD per EUR", ("fred_dexuseu",)),
    "fx_usd_per_gbp": _info("fx_usd_per_gbp", "GBP/USD", "USD per GBP", ("fred_dexusuk",)),
    "brent": _info("brent", "Brent", "USD/barrel", ("eia_brent",)),
    "sugar": _info("sugar", "Sugar", "US cents/lb", ("imf_sugar",)),
    "coffee": _info("coffee", "Coffee", "US cents/lb", ("imf_coffee",)),
    "palm_oil": _info("palm_oil", "Palm oil", "USD/t", ("imf_palm_oil",)),
    "lindt": _info("lindt", "Lindt", "CHF", ("yahoo_lisn",)),
    "barry_callebaut": _info("barry_callebaut", "Barry C.", "CHF", ("yahoo_barn",)),
    "cftc_net_noncomm": _info("cftc_net_noncomm", "CFTC funds", "contracts", ("cftc_cot",),
                              "Funds' net position (CFTC)"),
    "gscpi": _info("gscpi", "GSCPI", "std. dev.", ("nyfed_gscpi",),
                   "Supply chain pressure (GSCPI)"),
}
# Why each series is in the app (tooltip of the pick buttons, R2-S8).
REASONS: dict[str, str] = {sid: _CAT[sid].reason for sid in SERIES if sid in _CAT}
REASONS["rain_CIV"] = REASONS["rain_GHA"] = (
    "Rain in the cocoa regions decides the harvest. Here the 30-day rain minus its "
    "1991–2020 normal, in mm.")
CROSSES_ZERO_HELP: str = "Crosses zero: shown on its own scale."

# ---------- Settings ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
PERIODS: list[str] = ["1Y", "5Y", "10Y", "ALL"]
DEFAULT_PERIOD: str = "5Y"
MODES: dict[str, str] = {"index": "Indexed (start = 100)", "absolute": "Absolute values"}
DOWNLOAD: str = "Download view (CSV)"
DOWNLOAD_LABEL: str = "Export"
DEFAULT_SERIES: list[str] = ["coffee", "fx_chf_per_usd", "rain_CIV"]

# ---------- Chart 3 ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
MAIN_TITLE: str = "Cocoa against the series you picked"
MAIN_TEXT: str = "Pick up to 3 series. Cocoa is always shown."
PICK_TITLE: str = "Your comparison · up to 3 series"
COCOA_SLOT: str = "Cocoa futures · always shown"
FREE_SLOT: str = "+ Pick a series below"
CLEAR_ALL: str = "Clear all"
HINT_FREE: str = "Click a series to add it, click it again to remove it. {n} {places} left."
HINT_FULL: str = "All 3 places are taken. Click × to swap a series."
WARN_FULL: str = ("All 3 places are taken. Remove a series with × (or click it again in the "
                  "list), then pick the new one.")
SUB_INDEX: str = "{base} = 100 for every line, {period}. 200 means the value has doubled."
SUB_ABS: str = "Each series in its own unit, {period}."
STRIP_NOTE: str = "{unit} · own scale"
NOTHING_PICKED: str = "Pick up to 3 series above to compare them with cocoa."
LIMIT: str = "Correlation shows co-movement, not cause."
MAIN_EXTRA: str = "Monthly and weekly values are carried forward to the trading days."

# ---------- Episodes ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
EPI_TITLE: str = "When cocoa jumped, what did the rest do?"
EPI_TEXT: str = ("Change of every series over a fixed episode. If cocoa moved with the wider "
                 "market, the bars would look alike.")
EPI_LABEL: str = "Episode"
# Fixed episodes (decision C5): first and last month, monthly means. None = the last
# complete month; "period" = start of the chosen period.
EPISODES: dict[str, tuple[str, str | None]] = {
    "Cocoa surge": ("2023-01-01", "2024-12-01"),
    "Cocoa fall": ("2024-12-01", None),
    "Financial crisis": ("2008-07-01", "2009-03-01"),
    "Covid shock": ("2020-01-01", "2020-04-01"),
    "Selected period": ("period", None),
}
EPI_SENTENCE: str = ("From {start} to {end} cocoa {verb} by {change}. The largest move among "
                     "the other {n} series was {name} with {other}.")
EPI_ZERO: str = "Shown as start → end because they cross zero: {items}."
EPI_MISSING: str = "No data at the start or end of this episode: {names}."
EPI_EXTRA: str = "Monthly means of the first and the last month."

# ---------- Correlation ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
CORR_TITLE: str = "Does anything move with cocoa?"
CORR_TEXT: str = ("Correlation of every series with cocoa over the chosen period, on monthly "
                  "averages. +1 = always moves together, 0 = no link, −1 = always moves opposite.")
BASIS: dict[str, str] = {"changes": "Monthly changes", "levels": "Price levels"}
CORR_NOTE: str = ("Shaded band: −0.2 to +0.2, no meaningful link. Bold: series shown in the "
                  "chart above. Click a point to look closer below.")
UNCERTAIN: str = "Fewer than 24 months: result is uncertain."
RESULT_LABEL: str = "Result for this period"
VERDICT_CHANGES: str = ("series show **no meaningful link** with cocoa's monthly moves (r between "
                        "−0.2 and +0.2). The strongest is {name} with r = {r}, {word}.")
VERDICT_LEVELS: str = ("series look strongly linked on price levels (|r| ≥ 0.5). Most of this is "
                       "not a real link: any two series that trend over the same years correlate. "
                       "That is why the default compares monthly changes.")
CHECK: str = ("Check: the same method does find strong links between other markets, e.g. "
              "{a} × {b} r = {r}. So the weak result for cocoa is a real finding, not a flaw "
              "of the method.")
MEANS_TITLE: str = "What this means for purchasing"
MEANS_NO_LINK: str = (
    "Cocoa does not follow oil, currencies, other crops or the stock market. Watching those "
    "markets does not tell you when to buy cocoa. Its price is driven by its own supply, so the "
    "place to look is weather and climate in West Africa."
)
MEANS_LINK: str = (
    "Some series moved with cocoa in this period. Check in the detail view below whether the "
    "link holds over the years before you rely on it."
)
SUPPLY_LINK: str = "Go to Supply & climate"
SUPPLY_PAGE: str = "views/supply.py"

# ---------- Detail ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
DETAIL_TITLE: str = "Look closer at one series"
DETAIL_TEXT: str = ("Check one series in depth: month by month, with a time delay, and whether "
                    "the link holds over the years.")
DETAIL_SERIES: str = "Series"
LAG_LABEL: str = "Series leads cocoa by"
LAGS: dict[int, str] = {0: "0", 1: "1 month", 3: "3 months", 6: "6 months"}
SCATTER_TITLE: str = "Month by month"
SCATTER_TEXT: str = ("Each square is one month. Across: {name} ({how}). Up: cocoa (change "
                     "in %).")
ROLL_TITLE: str = "Link over time"
ROLL_TEXT: str = ("Correlation of monthly changes, rolling 24-month window, since 2002. "
                  "Shaded: the chosen period.")
CFTC_NOTE: str = ("Funds tend to follow the price trend, so this link likely runs from cocoa to "
                  "the funds, not the other way.")
TOO_FEW: str = "Not enough common months for this series in the chosen period."

# ---------- Good to know ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KNOW_TITLE: str = "Good to know"
KNOW_TEXT: str = (
    "Indexed means every line starts at 100 on the first day of the period, so 150 = +50 %. "
    "Rain, El Niño, fund positions and supply chain pressure can be negative and are shown on "
    "their own scale. Rain is the 30-day rain minus its 1991–2020 normal in mm (in % the dry "
    "season would give huge swings). Lindt & Sprüngli and Barry Callebaut shares are in CHF, "
    "everything else in the unit of its source. Only complete months enter the correlations "
    "and episodes."
)
DATA_PAGE: str = "views/data.py"
DATA_LINK: str = "All sources and limits"
NO_DATA: str = "There is no price data yet. Load it with “Update data” on the Data page."
