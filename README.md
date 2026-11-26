# Cocoa Price Risk Tool

A Streamlit app for procurement teams at chocolate makers. It answers the question
"Should we buy cocoa now or wait?" by showing how likely the cocoa price is to rise
in the coming weeks. So far the app contains the frame (header, sidebar navigation, footer), the Home page and the data layer: 15 data series from 6 public APIs in a SQLite database, and a plain Data page to update, inspect and export them. Further pages and the model follow.

## Requirements

- Python **3.15** from <https://www.python.org/downloads/> (macOS installer).
  The system Python on the Mac (3.9.6) is too old; it can stay installed next to it.

## Installation

Open a terminal in the folder `Cacao Application`:

```bash
cd ~/Desktop/"CS Projekt"/"Cacao Application"
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # app + test tools
```

Always create the venv with `python3.15`, not with `python3`, which can still be 3.9.6.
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

The click test `tests/test_e2e.py` opens the app in a headless browser and clicks through it like a person would.
It needs Playwright once: `python -m pip install playwright` and `python -m playwright install chromium`.
If Playwright is missing, the click test is skipped.

## Folder structure

```
Cacao Application/
├── app.py              # entrypoint: page config, DB check, CSS, header, sidebar nav, notice, page, footer
├── views/
│   ├── home.py         # Overview page (mockup V37)
│   ├── price.py        # Price page (mockup V2): price chart, volatility, heatmap, cross-check
│   ├── supply.py       # Supply & climate page: maps, conditions, price vs. weather, season, El Niño
│   ├── compare.py      # Compare page: chart 3, episodes, correlation with cocoa, detail with time delay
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
├── assets/style.css    # styles for header, footer and the Overview page
├── assets/img/         # cocoa pod picture and icons (SVG, palette colours only)
├── assets/geo/         # African country outlines (Natural Earth 1:110m) for the Supply maps
├── .streamlit/config.toml  # theme (colours)
├── tests/
│   ├── conftest.py     # temporary test database, empty cache per test
│   ├── fixtures/       # saved sample answers of every API (tests run without internet)
│   ├── test_app.py     # smoke tests of the frame and Home page (Streamlit AppTest)
│   ├── test_data_page.py  # Data page and "data is old" notice (AppTest)
│   ├── test_db.py      # database layer
│   ├── test_http.py    # download helper (retry, rate limit, offline)
│   ├── test_yahoo.py, test_open_meteo.py, test_noaa.py,
│   │   test_fred.py, test_cftc.py, test_gscpi.py   # one test file per loader
│   ├── test_update.py  # update of all sources, offline/error per source
│   ├── test_queries.py # read functions
│   └── test_e2e.py     # click test in a real browser (Playwright, test database via CRT_DB_PATH)
├── docs/               # AI log, changelog, contribution matrix, data_sources.md (sources, APA references)
├── requirements.txt    # pinned packages the app needs (also used by Streamlit Cloud)
├── requirements-dev.txt # requirements.txt + pytest and playwright for the tests
└── .gitignore          # files that never belong in the submission (.venv, caches)
```

## Use of AI

Parts of the code were written with the help of AI (Claude by Anthropic). AI-generated
code is marked with a comment block in the code, and every AI-assisted step is listed
in [`docs/ai_log.md`](docs/ai_log.md).
