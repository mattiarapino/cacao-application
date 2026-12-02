# User stories

## Purpose

We wrote these user stories at the start of the project, before any code existed. They
served as a shared brainstorm of the team: what the app should roughly do, for whom and
why, organised along the six course requirements (R1–R6). They gave us a common overview
and a starting point for the product. They were never meant as a fixed specification:
during development some stories changed or were dropped when the data or tests showed a
better way (see the table below and `docs/changelog.md`).

In the code, module docstrings refer to the stories by their ID (e.g. `R3-S9`).

## Where each story ended up

| Story | Title | Page | Main files |
|---|---|---|---|
| R1-S1 | Problem on the start page | Home | views/home.py, cocoa_risk/content.py |
| R1-S2 | Limits of the app | all pages | cocoa_risk/ui.py (limit_note), views/*.py |
| R1-S3 | Sources | Home, Data | cocoa_risk/references.py, views/data.py |
| R1-S4 | Problem pitch | video | – (not part of the code) |
| R1-S5 | First-visit tutorial | – | not built |
| R2-S1 | Cocoa price | Price | cocoa_risk/sources/yahoo.py, cocoa_risk/price_logic.py |
| R2-S2 | Rainfall data | Supply & climate | cocoa_risk/sources/open_meteo.py |
| R2-S3 | Price cross-check | Price, Data | cocoa_risk/price_logic.py, cocoa_risk/queries.py |
| R2-S4 | Database | all pages | cocoa_risk/db.py, cocoa_risk/queries.py |
| R2-S5 | Update data | Data, notice on every page | cocoa_risk/update.py, cocoa_risk/update_ui.py |
| R2-S6 | Additional data | Supply & climate, Procurement | cocoa_risk/sources/fred.py, cocoa_risk/sources/noaa.py |
| R2-S7 | Data overview | Data | views/data.py, cocoa_risk/data_logic.py |
| R2-S8 | Additional predictor data | Compare, Risk forecast | cocoa_risk/sources/cftc.py, gscpi.py, fred.py |
| R3-S1 | Price trend (chart 1) | Price | views/price.py |
| R3-S2 | Price and rain (chart 2) | Supply & climate | views/supply.py, cocoa_risk/supply_logic.py |
| R3-S3 | Drivers of the forecast (chart 3) | Risk forecast | views/model.py (render_drivers) |
| R3-S4 | Current risk (chart 4) | Risk forecast | views/model.py (_zone_figure), cocoa_risk/model_logic.py (risk_level) |
| R3-S5 | Model vs. baseline (chart 5) | Risk forecast | views/model.py (render_test) |
| R3-S6 | Consistent design | all pages | cocoa_risk/charts.py, assets/style.css |
| R3-S7 | Key figures at a glance | Home, Price, Supply, Procurement | cocoa_risk/ui.py (metric_row) |
| R3-S8 | Short explanation per chart | all pages | cocoa_risk/ui.py (section), content_*.py |
| R3-S9 | Compare indicators | Compare | views/compare.py, cocoa_risk/compare_logic.py |
| R4-S1 | Select the time period | Price, Supply, Compare, Risk forecast | cocoa_risk/state.py |
| R4-S2 | Set the risk threshold | – | not built as written: the risk zones are the thirds of all past swings |
| R4-S3 | Select the forecast horizon | – | not built as written: the model uses a fixed 20 trading days |
| R4-S4 | Calculate a purchase scenario | Procurement | views/procurement.py, cocoa_risk/procurement_logic.py |
| R4-S5 | Record purchase decisions | Procurement, Price | views/procurement.py, cocoa_risk/db.py |
| R4-S6 | Export results | Data, Price, Compare | views/data.py, cocoa_risk/price_logic.py (crosscheck_csv) |
| R4-S7 | Navigation | all pages | app.py, cocoa_risk/layout.py |
| R5-S1 | Feature table | Risk forecast | cocoa_risk/model_logic.py (FEATURES, build_features) |
| R5-S2 | Prediction target | Risk forecast | cocoa_risk/model_logic.py, docs/model.md |
| R5-S3 | Baselines | Risk forecast | cocoa_risk/model_logic.py (walk_forward) |
| R5-S4 | Walk-forward training | Risk forecast | cocoa_risk/model_logic.py (walk_forward) |
| R5-S5 | Metrics | Risk forecast | cocoa_risk/model_logic.py (metrics) |
| R5-S6 | Prediction function | Risk forecast | cocoa_risk/model_logic.py (run) |
| R5-S7 | Retrain | Risk forecast | views/model.py (render_details), cocoa_risk/queries.py |
| R5-S8 | Live signal for today | Risk forecast, Procurement | views/model.py, views/procurement.py |
| R5-S9 | Signal history | Risk forecast | views/model.py (render_history) |

## Original stories

## R1 - A clearly stated problem
**Requirement:** A problem that is solved by the application is clearly stated (e.g., business or consumer use case).

**Team target for 3 points:** A person outside the team understands within 30 seconds who has the problem, why it is expensive and how the app helps, backed by Lindt's own figures.
### R1-S1 - Problem on the start page
*As a procurement manager, I want to see right on the start page which problem the app solves, so that I know whether it is relevant to me.*

- The start page names the user, the problem and the benefit in at most 3 sentences

- At least 3 figures with a source (for example +11.8% prices in H1 2026, −7.5% volume, cocoa high of about 12,900 USD/t)

- 2 people outside the team can restate the problem in their own words afterwards
### R1-S2 - Limits of the app
*As a user, I want to know what the app can and cannot do, so that I can interpret the recommendation correctly.*

- Note "decision aid, not a guarantee" on the start page and next to the recommendation

- The forecast horizon (for example 20 trading days) is stated

- 1 to 2 sentences explain why the horizon is deliberately short
### R1-S3 - Sources
*As a reviewer, I want to trace the sources of the business figures, so that the use case is credible.*

- Page or expander "Sources" with links (Lindt H1 release 21.07.2026, annual report 2025, all data sources)

- HSG citation rules are followed
### R1-S4 - Problem pitch
*As a team, we want to tell the problem in the video in at most 30 seconds, so that enough time remains for the demo.*

- Pitch text written and timed (≤ 30 s)

- Covers user, problem and solution

- Taken over into the video script
### R1-S5 - First-visit tutorial
*As a new user, I want a step-by-step tutorial the first time I open the app, so that I learn what the app can do and how to use it.*

- The tutorial opens automatically on the first visit

- It has as many steps as needed, with one function explained per step

- It can be skipped at any time

- After it is finished or skipped, it does not open again by itself

- It can be reopened later from the navigation (R4-S7)
## 
## R2 - Data via API and database
**Requirement:** The application uses some data that is loaded via an API and/or provided via a database/database management system.

**Team target for 3 points:** Several real APIs and an own SQLite database, combined cleanly, with an update at the push of a button and an offline fallback.
### R2-S1 - Cocoa price
*As a user, I want to see the current cocoa price, so that I decide on the basis of today's market.*

- Daily CC=F prices via yfinance from at least 2000

- Latest data point at most 3 trading days old

- Unit USD/t checked

- Jumps at the contract roll flagged or cleaned
### R2-S2 - Rainfall data
*As a user, I want to see rainfall data from Côte d'Ivoire and Ghana, so that I recognize supply risks.*

- Open-Meteo API for 4 to 6 points in the cocoa belt (for example Soubré, Daloa, San-Pédro, Western and Ashanti region)

- One mean per country and day

- Coordinates documented in the code
### R2-S3 - Price cross-check
*As an analyst, I want the price data checked against a second source, so that I can trust it.*

- Monthly mean of CC=F compared with FRED PCOCOUSDM

- Deviation documented (target < 10%)

- Comparison shown as a small chart or table in the app
### R2-S4 - Database
*As a team, we want to store all data in a SQLite database, so that the app runs fast and offline.*

- cocoa.db with at least 3 tables (prices, weather, enso), date as key

- Data loaded via SQL queries (pd.read_sql)

- App starts without internet from the database alone
### R2-S5 - Update data
*As a user, I want to update the data with a button, so that I don't have to wait for an update.*

- Button "Update data" fetches only the missing days and writes them to the database

- Timestamp "As of: …" visible

- API errors show an understandable message instead of a crash
### R2-S6 - Additional data
*As an analyst, I want to use the El Niño index and the exchange rate, so that climate risks flow into the model and prices are readable in CHF.*

- NOAA RONI loaded monthly and mapped to days

- Optional: USD/CHF (FRED DEXSZUS) loaded
### R2-S7 - Data overview
*As an analyst, I want an overview of all data sets with their source and period, so that I know how current and reliable the data is.*

- Table with one row per data set: source, period covered, last date and number of rows

- The "As of" timestamp from R2-S5 is shown

- Gaps or missing days per data set are flagged
### R2-S8 - Additional predictor data
*As an analyst, I want further data that can influence cocoa prices, so that the charts and the model reflect more than price, rain and El Niño.*

- The team agrees on the final list of data sets and notes why each one is included

- Other commodity prices that move before or together with cocoa are loaded

- Logistics costs are loaded

- Fuel costs are loaded

- Further exchange rates are loaded, in addition to USD/CHF (R2-S6)

- Each data set is stored in the database (R2-S4) and refreshed by the update button (R2-S5)
## 
## R3 - Visualization
**Requirement:** The application visualizes some data that serves the use case.

**Team target for 3 points:** 5 charts each answer one concrete purchasing question, are interactive (Plotly) and consistently designed.
### R3-S1 - Price trend with forecast (chart 1)
*As a procurement manager, I want to see the price trend with the forecast, so that I can place the trend in context.*

- Line of the price (USD/t) over time

- Model signal of the last weeks overlaid

- Important events marked (for example the record high in Dec. 2024)

- Hover shows date and price
### R3-S2 - Price and rain (chart 2)
*As a procurement manager, I want to see price and rain side by side, so that I recognize the influence of the weather.*

- Two panels with a shared time axis

- Rain as deviation from the seasonal norm (mm or %)

- Country selectable (Côte d'Ivoire, Ghana, both)
### R3-S3 - Drivers of the forecast (chart 3)
*As a user, I want to see what drives today's forecast, so that I can trust it.*

- Bar chart of feature importance, sorted in descending order

- Understandable names ("price change 20 days" instead of ret_20)

- 1 sentence of explanation below the chart
### R3-S4 - Current risk (chart 4)
*As a procurement manager, I want to see the current risk at a glance, so that I can decide quickly.*

- Gauge or bar with the probability of a rise from 0 to 100%

- Color zones match the chosen threshold (R4-S2)

- Recommendation as text next to it
### R3-S5 - Model vs. baseline (chart 5)
*As a reviewer, I want to see whether the model beats the baseline, so that the ML claim can be checked.*

- Bars with the hit rate of model vs. baseline per horizon (for example 5, 10, 20, 40 days)

- Values directly on the bars
### R3-S6 - Consistent design
*As a user, I want a consistent, clean design, so that the app looks professional.*

- Fixed colors (for example cocoa brown for price, blue for rain)

- Every chart has a title, an axis label with unit and a source

- Works in the light and the dark Streamlit theme
### R3-S7 - Key figures at a glance
*As a procurement manager, I want the most important key figures at the top, so that I see the current situation immediately.*

- Shown: current price, change versus one month ago, current risk (probability), date of the latest data, our indicator and recent rainfall compared with the seasonal norm

- The key figures sit on the landing page, below the problem text from R1-S1

- Units are shown (USD/t)

- The figures update after a data update (R2-S5)
### R3-S8 - Short explanation per chart
*As a user, I want a short note under each chart, so that I understand what it shows without outside help.*

- Each chart has 1 to 2 sentences on what it shows and how to read it

- No technical abbreviation appears without an explanation

- A person outside the team can say what each chart shows
### R3-S9 - Compare indicators
*As a procurement manager, I want to choose which indicators are shown against each other, so that I can form my own picture of what moves cocoa prices.*

- The user picks any indicators to plot: price, rainfall, El Niño index, exchange rates and every other model input

- Indicators can be compared with the cocoa price and with each other in one chart

- Indicators with different units stay readable (for example indexed to 100 or on a second axis)

- The selected time period (R4-S1) applies

- Hover shows the date and the values with units
## 
## R4 - User interaction
**Requirement:** The application allows for some user interaction, e.g., adding additional data, selecting certain data, running certain data analyses.

**Team target for 3 points:** The interaction steers not only the display but also the analysis: set parameters, play through scenarios, record and export data. A date slider alone would be worth only 1 point.
### R4-S1 - Select the time period
*As a user, I want to select the time period, so that I can focus on the relevant phases.*

- Date range in the sidebar plus quick select (1M, 6M, 1Y, 5Y, All)

- All charts react at the same time

- An empty or invalid range shows a hint instead of an error
### R4-S2 - Set the risk threshold
*As a procurement manager, I want to set my own risk threshold, so that the recommendation fits our risk appetite.*

- Slider for the threshold (for example 50 to 80%)

- Recommendation text and color zones change immediately

- The default value is justified
### R4-S3 - Select the forecast horizon
*As an analyst, I want to select the forecast horizon, so that I can compare short- and medium-term risks.*

- Choice of 5, 10, 20 or 40 trading days

- One pre-trained model per horizon, or retraining in under 30 s

- Charts 1, 3, 4 and 5 update
### R4-S4 - Calculate a purchase scenario
*As a procurement manager, I want to calculate a purchase scenario, so that I can see the financial effect.*

- Input of quantity (t) and currency (USD or CHF)

- The app shows costs today vs. at +/– X % price change

- Inputs are validated (no negative quantities)
### R4-S5 - Record purchase decisions
*As a purchasing team, we want to record the purchase decisions we made, so that we can compare them with the signal later.*

- Form (date, quantity, price, note) saves to the database (R2-S4)

- Table of the entries with a delete function

- Comparison of the decision vs. the signal at that time is visible
### R4-S6 - Export results
*As a user, I want to export the results, so that I can share them in the team.*

- Download button for the filtered data (CSV) and the current recommendation

- File name contains the date
### R4-S7 - Navigation
*As a user, I want a clear navigation, so that I find all functions quickly.*

- Separate pages or tabs (for example Start, Dashboard, Scenario, Purchase decisions, Sources)

- The selected settings (period, horizon, threshold) stay when switching pages

- Every function can be reached in at most 3 clicks
## 
## R5 - Machine learning
**Requirement:** The application implements some machine learning (i.e., you train and use your own model).

**Team target for 3 points:** Methodically clean validation (walk-forward, no future data in training), honestly compared against baselines and used live in the app.
### R5-S1 - Feature table
*As an analyst, I want a clean feature table, so that the model learns from meaningful signals.*

- One row per trading day

- Features: return over 5/10/20 days, volatility over 20 days, rainfall deviation from the seasonal norm (30/90 days), RONI, month

- No values from the future (lags checked)

- 3 rows recalculated by hand
### R5-S2 - Prediction target
*As a team, we want to define the prediction target clearly, so that everyone measures the same thing.*

- Label "price in H trading days higher than today" (1/0) for H = 5, 10, 20, 40

- The last H rows without a label serve only the live signal

- Class distribution documented
### R5-S3 - Baselines
*As a reviewer, I want to see a baseline, so that it is clear whether the model adds value.*

- At least 2 baselines (momentum "the trend continues", majority class)

- Hit rate noted before the model is trained
### R5-S4 - Walk-forward training
*As an analyst, I want to train the model walk-forward, so that the test results are realistic.*

- TimeSeriesSplit or own walk-forward with at least 5 folds

- Automatic check: no test date before a training date

- Random forest plus at least 1 comparison model (for example logistic regression or gradient boosting)
### R5-S5 - Honest metrics
*As a reviewer, I want to see honest metrics, so that the model quality can be followed.*

- Accuracy, precision/recall and ROC-AUC per horizon, model vs. baselines

- Result in 1 sentence ("beats the baseline by X percentage points" or "does not")

- Values flow into chart 5 (R3-S5)
### R5-S6 - Prediction function
*As a developer, I want a simple prediction function, so that I can use the model in the app.*

- Model saved with joblib

- predict_risk(df, horizon) returns the probability and the feature importances

- Runs from a fresh script

- Load time in the app under 3 s (st.cache_resource)
### R5-S7 - Retrain
*As a user, I want to retrain the model with new data, so that the forecast stays current.*

- Button "Retrain model" after a data update

- Progress indicator during training

- New metrics are displayed
### R5-S8 - Live signal for today (ML Indicator)
*As a procurement manager, I want today's signal calculated from the latest data, so that my decision rests on current information.*

- After a data update, the signal for the latest trading day is calculated automatically

- The signal is shown for the selected horizon, with the date it refers to

- A warning appears if the latest data is older than 3 trading days
### R5-S9 - Signal history
*As a team, we want the daily signal stored with its date, so that we can show it on chart 1 and compare past decisions with it.*

- A database table stores date, horizon and probability for each day

- Each stored value uses only data available up to that date

- The history is filled for the periods covered by the walk-forward tests and extended daily with the live signal
