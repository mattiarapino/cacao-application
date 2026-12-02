"""Fixed texts of the Model page (R5) and of the model hint on the Procurement page.

Numbers are never written here: they are computed from the model results on every
run and put into the {placeholders}, so they always match the newest data.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

# GenAI: texts drafted with Claude from team spec; wording reviewed and edited by the team
KICKER: str = "Own machine learning model"
TITLE: str = "Risk signal: how much will the cocoa price swing next month?"
INTRO: str = ("Our own model reads price, weather, climate and market data and forecasts how "
              "strongly the cocoa price will move over the next 20 trading days. It is checked "
              "against simple rules of thumb.")
STEPS: list[tuple[str, str, str]] = [
    ("crt-model-today", "Forecast", "Risk next month"),
    ("crt-model-history", "Over time", "Forecast vs. reality"),
    ("crt-model-drivers", "Drivers", "What the model uses"),
    ("crt-model-test", "Test", "Model vs. simple rules"),
]
PERIODS: list[str] = ["1Y", "5Y", "10Y"]
DEFAULT_PERIOD: str = "5Y"
CURRENCIES: list[str] = ["USD", "CHF"]
TRAINING: str = ("Training the model on the newest data. This takes about 10 seconds, up to a "
                 "minute right after the app starts, and happens once per data update …")

# 1. Today
TODAY_TITLE: str = "Today's forecast"
TODAY_TEXT: str = ("How far the price is likely to move up or down within the next 20 trading "
                   "days, and how that compares with the past.")
KPI_SWING: str = "Expected swing next month"
KPI_SWING_NOTE: str = "± one typical move, 20 trading days"
KPI_RANGE: str = "Likely price range in 1 month"
KPI_RANGE_NOTE: str = "about 2 of 3 months stay inside"
KPI_LEVEL: str = "Risk level"
KPI_LEVEL_NOTE: str = "vs. every month since {first}"
KPI_DATA: str = "Based on data up to"
KPI_DATA_NOTE: str = "trained on {rows} trading days"
LEVEL_SENTENCE: dict[str, str] = {
    "Low": "Calmer than usual: waiting with purchases carries less price risk than normal.",
    "Normal": "A usual month: price risk is in the normal range of the last years.",
    "High": ("Rougher than usual: price swings are large, so fixing prices for part of the "
             "need reduces budget risk."),
}
ZONE_EXTRA: str = ("Zones: thirds of all actual 20-day swings since {first}. The rule "
                   "\"like the last 20 days\" would say {naive}.")
TODAY_LIMIT: str = ("The model forecasts the magnitude of potential price movements, not their "
                    "direction. It is based on historical patterns and provides neither a "
                    "guarantee nor investment advice.")

# 2. How it works
HOW_TITLE: str = "How the model works"
HOW_TEXT: str = ("Three steps, no black box. Every input enters only from the day it was "
                 "published, so the model never sees the future.")
HOW_STEPS: list[tuple[str, str]] = [
    ("Inputs", "Every trading day since {first} becomes one row with {n} measurements: price "
               "trend and past swings, rain in Côte d'Ivoire and Ghana, El Niño, fund positions, "
               "USD/CHF and supply chain pressure."),
    ("Random forest", "{trees} decision trees each learn simple rules from the past, such as "
                      "\"recent swings were much larger than usual\". Each tree gives its own "
                      "forecast."),
    ("Result", "The average of all trees is the forecast: today {swing} for the next 20 "
               "trading days. The model is retrained automatically after every data update."),
]

# 2b. Model details (makes the machine learning part visible)
DETAILS_TITLE: str = "Model details"
DETAILS_TEXT: str = ("The technical facts of the model, as computed in this run. The button trains "
                     "the model again from scratch on the data in the database.")
DETAILS_ROWS: list[tuple[str, str]] = [
    ("Algorithm", "Random forest regressor (scikit-learn {sklearn})"),
    ("Settings", "{trees} trees, at least {leaf} days per leaf, half the inputs per split, seed {seed}"),
    ("Target", "Volatility of the next {h} trading days, learned as ratio to the last 20 days"),
    ("Inputs", "{n} measurements per trading day from 6 sources"),
    ("Training data", "{rows} trading days, {first} to {last} (target known)"),
    ("Test", "Walk-forward, one model per year {t0}–{t1}, one-month gap, {days} test days"),
    ("Last training", "{at}, took {sec} seconds"),
]
RETRAIN: str = "Retrain model"
RETRAINED: str = "Model trained again on the current data."

# 3. History
HIST_TITLE: str = "Forecast and actual swing over time"
HIST_TEXT: str = ("Top: cocoa price.\nBottom: what the model forecast on each day, using only "
                  "data known on that day, against the swing that actually followed.")
HIST_FORECAST: str = "Model forecast"
HIST_ACTUAL: str = "Actual swing"
HIST_NAIVE: str = "Rule: like the last 20 days"
HIST_EXTRA: str = ("Swing = standard deviation of daily returns over 20 trading days, as a "
                   "monthly move in %. Values from the walk-forward test since {first}.")
HIST_LIMIT: str = ("The actual swing of the last 20 trading days is not known yet, so the lines "
                   "end one month before today.")

# 4. Drivers
DRIVERS_TITLE: str = "What drives the forecast"
DRIVERS_TEXT: str = ("How much worse the forecast gets when one input is shuffled, measured in "
                     "the test years. Higher bars mean the model relies more on that input.")
DRIVERS_SENTENCE: str = ("Price swings and trends carry {top} % of the weight. Weather, El Niño "
                         "and the other inputs add {rest} %: they move prices over seasons, "
                         "but say little about the next month's swing.")
DRIVERS_EXTRA: str = "Permutation importance in the test years, sums to 100 %."

# 5. Test
TEST_TITLE: str = "Does the model beat simple rules?"
TEST_TEXT: str = ("A model is only useful if it is more accurate than a rule anyone could apply "
                  "without data. All numbers come from years the model had never seen.")
TEST_SENTENCE: str = ("On average the model is off by {rf} % of the actual swing. The rule "
                      "\"like the last 20 days\" is off by {n20} %, so the model is {gain} % "
                      "more accurate. Against \"like the last 60 days\" ({n60} %) it is {vs60}.")
TEST_COLS: list[str] = ["Method", "Average error", "Error, %-points", "Closer than 20-day rule"]
TEST_EXTRA: str = ("Walk-forward test: for each year from {first} the models are trained only "
                   "on earlier years (with a one-month gap) and tested on that year. "
                   "{days} test days.")
TEST_LIMIT: str = ("Neighbouring days share most of their 20-day window, so the test has fewer "
                   "independent cases than days. Small differences are within noise.")

# 6. Foot
FOOT_TITLE: str = "Limits of the model"
FOOT_TEXT: str = ("The model learns from 2010 onwards and can only repeat patterns it has seen. "
                  "Sudden events (crop failures, policy changes) can move prices far beyond the "
                  "forecast, as in 2024. Use it as one signal next to the market view of the "
                  "buying team.")
SOURCE_KEYS: list[str] = ["yahoo_ccf", "open_meteo", "noaa_roni", "cftc_cot", "fred_dexszus",
                          "nyfed_gscpi", "breiman_2001", "pedregosa_2011"]
NO_MODEL: str = "Not enough data to train the model yet. Update the data on the Data page."

# Procurement hint
PROC_TITLE: str = "Model hint: price risk next month"
PROC_TEXT: str = "What our own model expects for the next 20 trading days, applied to your quantity."
PROC_SENTENCE: str = ("Our model expects a typical price swing of ±{swing} over the next 20 "
                      "trading days. Risk level: {level}. For {q} t this means a cost of about "
                      "{lo} to {hi} in roughly 2 of 3 cases.")
PROC_LINK: str = "How the model works and how well it is tested"
