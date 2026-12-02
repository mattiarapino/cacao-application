"""Fixed texts of the Data page (views/data.py), in English like the whole app.

Rule: no "today" or "last year" in fixed sentences; every number that comes from the
data (rows, dates, counts) is filled in live. Publication delays in the limits come
from catalog.publication_lag_days, so text and data never drift apart.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

PAGE: str = "views/data.py"

# ---------- Head ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KICKER: str = "Data"
TITLE: str = "Where every number comes from"
INTRO: str = (
    "Six public sources feed one database. Every chart in this app reads from it, so the "
    "whole app stays usable even when a source is offline."
)

# ---------- Pipeline ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
PIPE_TITLE: str = "Sources, database, pages"
PIPE_TEXT: str = "How the data flows: each source is loaded into the app's own database, and the pages only read from there."
PIPE_SOURCES: str = "6 public sources"
PIPE_DB: str = "Own database"
PIPE_PAGES: str = "Pages of the app"
PIPE_SERIES: str = "{n} series"
PIPE_READS: str = "reads {n}"
PIPE_SOON: str = "follows"
PIPE_OK: str = "All {n} series checked without an error. Last update {when}."
PIPE_BAD: str = "{bad} of {n} series failed in the last update ({when}). The stored data stays in use."
PIPE_NEVER: str = "No update has run yet. Load the data with “Update data” below."
PIPE_RULE: str = "The app never calls an API while you browse. Only “Update data” does."
PIPE_FILTER: str = "Show source"

# ---------- Update ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
UP_TITLE: str = "Update"
UP_TEXT: str = ("Loads only the missing days from every source. If a source fails, the app keeps "
                "working with the data already stored.")
UP_BUTTON: str = "Update data"
UP_LAST: str = "Last update: {when}"
UP_FROM_LOG: str = "Result of the last update, from the update log ({when})."
UP_DETAILS: str = "Details per series"
UP_COLUMNS: tuple[str, ...] = ("Source", "Series", "Result", "New rows")

# ---------- Coverage ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
COV_TITLE: str = "How far back the data goes"
COV_TEXT: str = ("One bar per data set, from its first to its newest value. Click a bar to open "
                 "the data set in the table below.")
COV_TOPIC: str = "Topic"
COV_LEGEND: list[tuple[str, str]] = [("ok", "up to date"), ("wait", "waiting for the source"),
                                     ("fail", "last update failed")]
COV_SOURCE: str = "Source: own database, see the list of references below."

# ---------- Overview table ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
TAB_TITLE: str = "All data sets"
TAB_TEXT: str = "Search, sort by clicking a column head, and select a row to see its details."
TAB_SEARCH: str = "Search data sets"
TAB_SEARCH_PH: str = "e.g. sugar, FX, FRED"
TAB_COUNT: str = "{shown} of {total} data sets · {rows} rows"
TAB_NONE: str = "No data set matches. Clear the search or the filters."
DET_REASON: str = "Why it is in the app"
DET_UNIT: str = "Unit"
DET_PUB: str = "Published"
DET_GAP: str = "Longest gap"
DET_USED: str = "Used on"
DET_LINK: str = "Open the source"
DET_MINI: str = ("Last 5 years as stored in the database (monthly means). A jump or a flat line "
                 "here points to a data problem.")
DET_HINT: str = "Select a row in the table, or click a bar in the chart above, to see its details."

# ---------- Quality ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
Q_TITLE: str = "Can the data be trusted?"
Q_TEXT: str = "Three checks that run on the stored data every time the page opens."
Q_XCHECK: str = "Price matches an independent source"
Q_XCHECK_TEXT: str = ("Mean gap between CC=F and the IMF cocoa price over {n} months since Jan "
                      "2015. Largest: {month} {value}.")
Q_XCHECK_LINK: str = "Details on the Price page"
Q_WEATHER: str = "Weather from the growing regions"
Q_WEATHER_TEXT: str = "Daily since {first} at 6 locations: 3 in Côte d'Ivoire, 3 in Ghana."
Q_LOG: str = "Last update without errors"
Q_LOG_TEXT: str = "The update log holds {checks} checks so far, {errors}."

# ---------- Export ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
EX_TITLE: str = "Download the data"
EX_TEXT: str = "Pick data sets and a period. The file is built from the database as you choose."
EX_SERIES: str = "Data sets"
EX_PERIOD: str = "Period"
EX_FROM: str = "From"
EX_TO: str = "To"
EX_PREVIEW: str = ("{rows} rows × {cols} columns, about {kb} KB. Monthly and weekly values repeat "
                   "until the next one is published.")
EX_EMPTY: str = "No data in this period."
EX_BUTTON: str = "Download CSV"
EX_DEFAULT: list[str] = ["cocoa_close", "fx_chf_per_usd"]

# ---------- Limits ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
LIM_TITLE: str = "Limits of this tool"
LIM_TEXT: str = "What the app can and cannot tell you."
LIM_JUMP: str = "Jump to the limits of this tool"
LIMITS: list[tuple[str, str]] = [
    ("Not investment advice.",
     "The app shows data and scenarios to support a purchase decision. It does not tell you "
     "when to buy, and it does not guarantee any price."),
    ("Data arrives with a delay.",
     "Each source publishes on its own schedule: the cocoa price daily, exchange rates and "
     "Brent {fx} later, the El Niño index {roni} after its three-month season ends, and the "
     "monthly IMF prices {imf} after the month ends. The newest weather days can still change, "
     "so every update loads the last days again."),
    ("The cocoa price is a continuous futures series.",
     "CC=F always follows the nearest contract. When one contract expires and the next takes "
     "over, the price can jump without any real market move. Such days are flagged on the "
     "Price page; the stored prices are never changed."),
    ("Weather comes from 6 locations.",
     "Three points in Côte d'Ivoire and three in Ghana stand for whole growing regions. They "
     "are reanalysis values (ERA5), not station measurements, and local rain can differ."),
    ("Patterns from the past may not repeat.",
     "Comparisons and any model signal are based on historical data. A correlation shows that "
     "two series moved together, not that one caused the other."),
]

# ---------- References ----------
# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
REF_TITLE: str = "Sources and references"
REF_TEXT: str = ("Every source used anywhere in this app, in one list (APA 7). Other pages cite "
                 "them in short form, for example ({example}), and link here.")
REF_TERMS: list[tuple[str, str]] = [
    ("Public data", "FRED, NOAA, CFTC and the New York Fed publish their data for free use."),
    ("Open-Meteo", "Free for non-commercial use. Weather data by Open-Meteo.com, CC BY 4.0."),
    ("Yahoo Finance", "Read through the unofficial yfinance package, here for a university "
                      "project only."),
]
REF_KINDS: dict[str, str] = {"all": "All", "data": "Data sets", "text": "Reports and studies",
                             "soft": "Software and AI"}
REF_COUNT: str = "{shown} of {total} references"
REF_HEAD: tuple[str, str] = ("Reference (APA 7)", "Used on")
REF_COPY: str = "Copy the reference list"
REF_POINTS: str = "Weather locations"
REF_POINTS_TEXT: str = ("Country values are the mean of the three locations. The normal is the "
                        "mean of the same calendar days in 1991–2020.")
USED_WHOLE_APP: str = "whole app"
USED_CODE: str = "code (see AI log)"
NO_DATA: str = "There is no data yet. Load it with “Update data” above."
