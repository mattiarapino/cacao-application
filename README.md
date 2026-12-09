# Cocoa Price Risk Tool

A Streamlit app for procurement teams at chocolate makers (business case: Lindt &
Sprüngli). Cocoa prices can quadruple within a year, and a buyer has to decide when
and how much to buy. The app answers "How risky is the cocoa price right now, and what
does that mean for our next purchase?" with live data, clear charts and an own
machine learning model.

## What the app does

| Page | Question it answers |
|---|---|
| **Home** (`views/home.py`) | Why cocoa price risk matters, what timing a purchase can cost, market today |
| **Price** (`views/price.py`) | How did the price move, how volatile is it, can we trust the data (cross-check with the IMF price)? |
| **Supply & climate** (`views/supply.py`) | Is a supply problem building up in Côte d'Ivoire and Ghana (rain, temperature, El Niño)? |
| **Compare** (`views/compare.py`) | Does anything move with cocoa (FX, oil, sugar, coffee, shares, fund positions)? |
| **Risk forecast** (`views/model.py`) | Our random forest: how strongly will the price swing over the next month? |
| **Procurement** (`views/procurement.py`) | What does a purchase cost in USD/CHF, what if I wait, which strategy is safer? Record own decisions. |
| **Data** (`views/data.py`) | Where every number comes from: update, coverage, quality checks, CSV export, APA 7 references |

## How the code is organised

The code follows Streamlit's execution model: every click reruns the script, so
expensive work is cached and the pages only read from a local SQLite database.

```
APIs (yfinance, Open-Meteo, NOAA, FRED, CFTC, NY Fed)
  └─ cocoa_risk/sources/*.py   one loader per API, returns clean DataFrames
      └─ cocoa_risk/update.py  loads only missing days, one status per source
          └─ data/cocoa.db     SQLite (cocoa_risk/db.py: schema, upsert, update log, purchases)
              └─ cocoa_risk/queries.py   cached read functions (st.cache_data / st.cache_resource)
                  └─ cocoa_risk/*_logic.py   pure calculations, no Streamlit, unit-tested
                      └─ views/*.py          one file per page: layout, charts, widgets
```

Each page has three files with a fixed role: `views/<page>.py` (what is shown),
`cocoa_risk/<page>_logic.py` (how it is calculated) and `cocoa_risk/content_<page>.py`
(fixed texts and sources). Shared pieces live in `ui.py` (sections, key figures,
settings bar), `charts.py` (one Plotly style), `state.py` (currency and period kept
across pages) and `references.py` (one APA 7 list for the whole app).

## Code documentation

- Every Python file starts with a module docstring: what the file does, where it sits
  in the data flow above and which user stories it covers (IDs like `R3-S9` refer to
  [`docs/user_stories.md`](docs/user_stories.md), which also maps each story to its page
  and files; decisions like `P1` or `D4` to the technical plans).
- Every function and class has a docstring (Google style: `Args:` / `Returns:` where
  they are not obvious from the signature). Units are written out (USD/t, %, trading days).
- Every logical code block inside a function starts with a short comment that says what
  the block does, so the code can be followed by reading the comments alone. Inline
  comments explain *why*: contract roll jumps, publication lags, walk-forward gaps,
  caching, Streamlit workarounds (e.g. `st.html` stripping inline SVG).
- Every function, class and text/constant section carries a `# GenAI:` line directly
  above it that documents the use of generative AI for exactly that block (see
  [Use of AI](#use-of-ai)).
- Long view files are split into numbered sections (`# ---------- 3. Key figures ----------`)
  in the same order as the page.

## Requirements

- Python **3.13 or newer** from <https://www.python.org/downloads/> (tested with 3.13 and 3.15).
  The code uses f-string syntax from Python 3.12+, so older versions (e.g. the Mac system
  Python 3.9.6) cannot run it; they can stay installed next to it.

## Installation

Open a terminal in the folder `Cacao Application`:

```bash
cd "Cacao Application"                 # the unzipped project folder
python3.15 -m venv .venv               # or python3.13 / python3.14
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt        # app only (requirements-dev.txt adds the test tools)
```

Create the venv with an explicit version (`python3.15`, `python3.13`, ...), not with plain
`python3`, which on a Mac can still be 3.9.6.
If Conda is active in your terminal (prompt starts with `(base)`), run `conda deactivate` first.
The `.venv/` folder stays on each laptop and is not shared or put into the submission ZIP.

## Start

```bash
streamlit run app.py
```

The app opens at <http://localhost:8501> on the Home page.

## Data

All data lives in the SQLite database `data/cocoa.db`, which is part of the project, so
the app also runs without internet. The pages only read from this file.

- **Update in the app:** page *Data* → button *Update data*. It loads only the missing
  days from every source and shows a status per source. If the data is older than one
  day, a notice with an *Update now* button appears under the header.
- **Fill or update from the terminal** (venv active, in this folder):

  ```bash
  python scripts/build_database.py
  ```

  On an empty database this loads the full history in about 2–3 minutes.
- **Sources, units and findings:** see [docs/data_sources.md](docs/data_sources.md).

| Code | Purpose |
|---|---|
| `cocoa_risk/sources/*.py` | One loader per API (yfinance, Open-Meteo, NOAA, FRED, CFTC, NY Fed) |
| `cocoa_risk/catalog.py` | List of all 15 series with unit, link and reason |
| `cocoa_risk/db.py` | Tables, writing and reading (SQLite) |
| `cocoa_risk/update.py` | Update of all sources, status per source |
| `cocoa_risk/queries.py` | Read functions for the pages (charts, key figures, export) |
| `cocoa_risk/update_ui.py`, `views/data.py` | Update button, notice, Data page |

The app uses a light theme only: white is the main colour of the palette (design decision E5).

## Tests

```bash
pytest
```

The suite runs without internet (saved API answers in `tests/fixtures/`) on a
temporary test database:

- **Unit tests** for every loader, the database layer, the update and all `*_logic.py`
  files, including the ML model (look-ahead check: changing future prices must not
  change past features; same result on every run).
- **AppTests** (`tests/test_app.py`, `tests/test_data_page.py`) render every page with
  Streamlit's testing API and recompute key numbers independently with SQL.
- **Consistency tests** (`tests/test_consistency.py`): palette colours only, the same
  facts and sources on every page.
- **Click test** `tests/test_e2e.py` opens the app in a headless browser and clicks
  through it like a person would (phone to wide screen). It needs Playwright once:
  `python -m pip install playwright` and `python -m playwright install chromium`.
  If Playwright is missing, the click test is skipped.

## Machine learning model (short version)

`cocoa_risk/model_logic.py` trains a random forest (scikit-learn, 200 trees) that
forecasts the volatility of the cocoa price over the next 20 trading days, from 14
inputs per trading day since 2010 (past volatility and trend, rain vs. normal in
Côte d'Ivoire and Ghana, El Niño index, fund positions, USD/CHF, supply chain index,
month). Every input only enters on the day it was published, so the model never
sees the future. A yearly walk-forward test (train on all years before, test on the
next one, from 2015) compares it with a linear model and two simple rules; the
results, drivers and today's forecast are recomputed after every data update.
Model description: [`docs/model.md`](docs/model.md).

## Folder structure

```
Cacao Application/
├── app.py              # entrypoint: page config, DB check, CSS, header, sidebar nav, notice, page, footer
├── views/
│   ├── home.py         # Overview page (mockup V37)
│   ├── price.py        # Price page (mockup V2): price chart, volatility, heatmap, cross-check
│   ├── supply.py       # Supply & climate page: maps, conditions, price vs. weather, season, El Niño
│   ├── compare.py      # Compare page: chart 3, episodes, correlation with cocoa, detail with time delay
│   ├── model.py        # Model page (R5): own random forest forecasts next month's price swing, honest test
│   ├── procurement.py  # Procurement page: price scenario, price and franc, buying strategies, purchase record
│   └── data.py         # Data page: update, data overview, CSV export, sources
├── cocoa_risk/         # reusable parts
│   ├── config.py       # title, palette, navigation, paths, DB path, weather points, norm period
│   ├── layout.py       # CSS, header, sidebar navigation, footer
│   ├── content.py      # fixed texts of the Overview page, APA 7 source list
│   ├── ui.py           # shared page building blocks (head, settings bar, key figures, sections)
│   ├── charts.py       # one Plotly style for all charts
│   ├── state.py        # currency and period kept across pages
│   ├── formatting.py   # one number and date format for all pages
│   ├── references.py   # central APA 7 list of all sources
│   ├── facts.py        # fixed facts from reports, written down once
│   ├── price_logic.py  # calculations of the Price page (volatility, heatmap, cross-check)
│   ├── content_price.py  # fixed texts and the three fixed events of the Price page
│   ├── supply_logic.py # calculations of the Supply page (anomalies, normal band, 30 days per point)
│   ├── content_supply.py # fixed texts of the Supply page
│   ├── compare_logic.py # calculations of the Compare page (choice of series, correlation, lag)
│   ├── content_compare.py # fixed texts, series names and episodes of the Compare page
│   ├── model_logic.py  # own ML model: features without look-ahead, walk-forward test, forecast (scikit-learn)
│   ├── content_model.py # fixed texts of the Model page and the Procurement hint
│   ├── procurement_logic.py # calculations of the Procurement page (scenario, past moves, replay, purchases)
│   ├── content_procurement.py # fixed texts of the Procurement page
│   ├── data_logic.py      # calculations of the Data page (freshness, update summary, table, export)
│   ├── content_data.py    # fixed texts of the Data page
│   ├── home_logic.py   # calculations of the Overview page (price story, timing cost)
│   ├── catalog.py      # list of all 15 data series (unit, source, link, reason)
│   ├── db.py           # SQLite tables, writing (upsert), reading, update log, purchases
│   ├── update.py       # update of all sources, only missing days, status per source
│   ├── update_ui.py    # update button with progress, "data is old" notice
│   ├── queries.py      # read functions for the pages (price, weather, El Niño, compare, KPIs)
│   └── sources/        # one loader per API
│       ├── http.py     # shared download: timeout, retry, wait after HTTP 429
│       ├── yahoo.py    # cocoa futures CC=F (with roll-jump flags), Lindt, Barry Callebaut
│       ├── open_meteo.py  # rain, temperature, soil moisture at 6 locations
│       ├── noaa.py     # El Niño index RONI
│       ├── fred.py     # IMF cocoa price, exchange rates, Brent, sugar, coffee, palm oil
│       ├── cftc.py     # net position of funds in cocoa (Commitments of Traders)
│       └── gscpi.py    # NY Fed Global Supply Chain Pressure Index
├── data/cocoa.db       # the SQLite database with all data (part of the submission)
├── scripts/
│   ├── build_database.py     # fill or update the database from the terminal
│   └── smoke_test_sources.py # one-off check of every API (result in smoke_test_result.csv)
├── assets/style.css    # all styles: frame, shared building blocks, one block per page
├── assets/img/         # cocoa pod picture and icons (SVG, palette colours only)
├── assets/geo/         # African country outlines (Natural Earth 1:110m) for the Supply maps
├── .streamlit/config.toml  # theme (colours)
├── tests/
│   ├── conftest.py     # temporary test database, empty cache per test
│   ├── fixtures/       # saved sample answers of every API (tests run without internet)
│   ├── test_app.py     # AppTests of the frame and every page (Streamlit AppTest)
│   ├── test_data_page.py  # Data page and "data is old" notice (AppTest)
│   ├── test_db.py      # database layer
│   ├── test_http.py    # download helper (retry, rate limit, offline)
│   ├── test_yahoo.py, test_open_meteo.py, test_noaa.py,
│   │   test_fred.py, test_cftc.py, test_gscpi.py   # one test file per loader
│   ├── test_update.py  # update of all sources, offline/error per source
│   ├── test_queries.py # read functions
│   ├── test_*_logic.py # calculations of each page and the ML model
│   ├── test_foundation.py, test_consistency.py  # shared building blocks, same facts and colours everywhere
│   └── test_e2e.py     # click test in a real browser (Playwright, test database via CRT_DB_PATH)
├── docs/               # AI log, changelog, contribution matrix, data sources, model, user stories
├── requirements.txt    # pinned packages the app needs (also used by Streamlit Cloud)
├── requirements-dev.txt # requirements.txt + pytest and playwright for the tests
└── .gitignore          # files that never belong in the submission (.venv, caches)
```

## Use of AI

Large parts of the code were written with the help of generative AI (Claude by
Anthropic), as allowed by the course rules. The use of AI is documented on three levels:

1. **Per code block:** a `# GenAI:` line directly above every function, class and
   text/constant section says how AI was used for that block and how the team checked it:
   - `generated (Claude) from team spec` – Claude wrote the code from the team's
     requirements, design decisions and data choices; the team reviewed it.
   - `texts drafted with Claude …; wording reviewed and edited by the team` – user-facing
     texts that the team rewrote where needed (e.g. after the team feedback round).
   - `assisted` – code written or reworked by the team, with Claude only helping
     (explaining, debugging, small fixes).
   - `tested in …` / `checked …` – the test file(s) or manual check that verify the block.
2. **Per file:** the module docstring says that the file contains AI-generated code.
3. **Per step:** [`docs/ai_log.md`](docs/ai_log.md) lists every AI-assisted step with
   date, file, function, purpose and what the team checked.
Requirements and design decisions came from the team, which reviewed every step.

Reference (APA 7): Anthropic. (2026). *Claude* [Large language model]. https://claude.ai

AI was not used as a source of facts (every figure has a primary source) and received no
confidential data. Summary for the declaration of authorship:
[`docs/declaration_of_aids.md`](docs/declaration_of_aids.md).
