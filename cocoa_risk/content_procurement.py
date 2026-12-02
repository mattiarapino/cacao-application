"""Fixed texts of the Procurement page (views/procurement.py), in English like the whole app.

Rule: no "today" or "last year" in fixed sentences; dates are absolute and every
number that comes from the data is filled in live. Sources from
cocoa_risk/references.py (APA 7). Quantity default and quick picks come from the
Overview page (content.py), so both pages use the same numbers (decision B1).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from cocoa_risk import content

PAGE: str = "views/procurement.py"

# ---------- Head and steps ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KICKER: str = "Procurement"
TITLE: str = "Know what a purchase costs before you buy"
INTRO: str = (
    "Test price and currency scenarios on your own volume, compare buying strategies on 26 "
    "years of data, and keep a record of every decision."
)
STEPS: list[tuple[str, str, str]] = [
    ("crt-proc-scenario", "Scenario", "What if the price moves?"),
    ("crt-proc-currency", "Currency", "USD and CHF together"),
    ("crt-proc-strategy", "Strategy", "Buy now, spread or wait?"),
    ("crt-proc-record", "Record", "Log the decision"),
]

# ---------- Settings ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
QTY_LABEL: str = "Quantity to buy (t)"
QTY_DEFAULT: int = content.QUANTITY_DEFAULT
QTY_MAX: int = content.QUANTITY_MAX
QTY_PICKS: list[int] = content.QUANTITY_PICKS
QTY_PICKS_LABEL: str = "Quick picks"
ZERO_QUANTITY: str = content.ZERO_QUANTITY
NO_DATA: str = "There is no price data yet. Load it with “Update data” on the Data page."

# ---------- Key figures ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KPI_PRICE: str = "Cocoa price"
KPI_FX: str = "Exchange rate"
KPI_COST: str = "Cost of {q} t today"
KPI_RANGE: str = "Likely range in 3 months"
KPI_RANGE_NOTE: str = "90 % of 3-month moves since 2000"
NO_FX: str = "No exchange rate yet: CHF values cannot be shown. Update the data on the Data page."

# ---------- 1 Scenario ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
SC_TITLE: str = "What if the price moves?"
SC_TEXT: str = (
    "Move the slider to see what your quantity costs if the price changes. The lower panel shows "
    "how often a move of this size actually happened since 2000, so you can tell a realistic "
    "scenario from an extreme one."
)
SC_SLIDER: str = "Price change"
SC_HORIZON: str = "Time until purchase"
HORIZON_LABELS: dict[int, str] = {1: "1 month", 3: "3 months", 6: "6 months"}
SC_TODAY: str = "Buy today"
SC_IF: str = "If the price {verb} {x} %"
SC_DIFF: str = "Difference"
SC_TOP: str = "Total cost of your quantity"
SC_BOTTOM: str = ("How often the price moved this much within {h} (share of all periods since "
                  "2000)")
SC_SENTENCE: str = (
    "Since 2000, the price {verb} by {x} % or more within {h} in {share} of all periods, so this "
    "scenario is {word}. Every 10 % move changes your cost by {step}."
)
SC_WORDS: dict[str, str] = {"extreme": "extreme", "uncommon": "uncommon but real",
                            "common": "common"}
SC_ZERO: str = (
    "Since 2000, 90 % of all {h} periods ended between {p5} and {p95} %. Every 10 % move changes "
    "your cost by {step}."
)
SC_LEGEND: str = ("Shaded: middle 90 % of past moves · Bege bars: past moves · dark bars: as "
                  "large as your scenario or larger")
SC_LIMIT: str = "Shares of past periods, not probabilities. Periods overlap and the future can differ."
SC_EXTRA: str = "Cocoa futures CC=F, daily closes since 2000."

# ---------- 2 Currency ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
FX_TITLE: str = "USD and CHF together"
FX_TEXT: str = (
    "Cocoa is quoted in US dollars, but Lindt reports its costs in Swiss francs. Each cell shows the cost of "
    "your quantity in CHF for one combination of cocoa price and exchange rate. Click a cell to "
    "use its price change in the scenario above."
)
FX_X: str = "Cocoa price change"
FX_Y: str = "USD/CHF change"
FX_FACT: str = "A 10 % weaker franc raises the cost as much as a 10 % higher cocoa price."
FX_SENTENCE: str = "Values in CHF million for {q} t. Selected: price {p} % and franc rate {f} % gives {v}."
FX_HELP: str = ("The axis of ±10 % covers 90 % of 3-month moves of USD/CHF since 2000 "
                "({lo} % to {hi} %).")
FX_TOAST: str = "Scenario set to price {p} %"
FX_EXTRA: str = "Centre cell = today."

# ---------- 3 Strategy ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
ST_TITLE: str = "Buy everything now, spread, or wait?"
ST_TEXT: str = (
    "We replayed every month since 2000: a buyer who needs cocoa in a few months can buy it all "
    "in the first month, buy equal parts every month, or wait and buy it all in the last month. "
    "The bars show how much more or less each choice cost compared with buying in the first month."
)
ST_MONTHS: str = "Months until the cocoa is needed"
ST_ROWS: dict[str, tuple[str, str]] = {
    "today": ("Buy all today", "price fixed at once"),
    "spread": ("Spread over {m} months", "equal part every month"),
    "wait": ("Wait and buy at the end", "all in month {m}"),
}
ST_SENTENCE: str = (
    "Over {m} months, waiting cost up to {wait} in the worst 5 % of cases, spreading up to "
    "{spread}. For {q} t that is {wait_cost} vs. {spread_cost} of extra cost."
)
ST_HALF: str = " Spreading does not beat the market on average, but it roughly halves the risk of a bad timing."
ST_LEGEND: str = ("Line: 90 % of outcomes · bar: middle 50 % · square: median · "
                  "diamond: worst month since 2000")
ST_EXTRA: str = "CC=F monthly averages {first} – {last}; all three strategies measured on monthly averages."
ST_LIMIT: str = "Past outcomes, no forecast. Monthly averages, no fees or storage costs."

# ---------- 4 Record ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
REC_TITLE: str = "Purchase decisions"
REC_TEXT: str = (
    "Save each purchase with date, quantity, price and a short reason. Decisions are stored in the "
    "app's database, appear on the price chart here and on the Price page, and show the market "
    "situation of that day for later review."
)
F_DATE: str = "Date"
F_QTY: str = "Quantity (t)"
F_PRICE: str = "Price (USD/t)"
F_NOTE: str = "Note"
F_NOTE_PH: str = "e.g. Coverage for Easter 2027"
F_SAVE: str = "Save decision"
F_HELP: str = ("Leave the price empty to use the CC=F close of the chosen day (close on {day}: "
               "{close} USD/t). The price is always in USD/t.")
SAVED: str = "Decision saved: {q} t at {p} USD/t on {day}."
SAVED_CLOSE: str = " The close of {day} was used as price."
NO_CLOSE: str = "There is no CC=F close on or before this date. Enter the price you paid."
SUMMARY: str = ("You recorded {n} {purchases} with {t} t at an average of {avg} USD/t. At today's "
                "price the same cocoa would cost {diff} {direction}.")
NONE_YET: str = "No purchases recorded yet. Use the form above to add the first one."
TOTAL: str = "Total {t} t · average {avg} USD/t · cost {cost} · paid vs. today {diff}"
CHART_AVG: str = "My average"
TABLE_NOTE: str = ("“Paid vs. today”: what you paid more (+) or less (−) than the same cocoa costs "
                   "at today's price. CHF uses the USD/CHF rate of the purchase day (FRED). Market "
                   "that day from CC=F, Open-Meteo (Côte d'Ivoire, 30 days vs. normal) and NOAA "
                   "(El Niño index known on that day). Select rows to highlight them in the chart "
                   "or to delete them.")
DELETE: str = "Delete selected ({n})"
DELETE_ASK: str = "Delete {n} {purchases}? This cannot be undone."
DELETED: str = "{n} {purchases} deleted."

# ---------- Foot ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
FOOT_LIMIT: str = ("Decision aid, not a guarantee. Scenarios and replays use past data and do "
                   "not predict where the price goes; the own model only estimates how "
                   "strongly it may move.")
DATA_PAGE: str = "views/data.py"
DATA_LINK: str = "All sources and limits"
