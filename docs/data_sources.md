# Data sources

All data of the Cocoa Price Risk Tool comes from free public sources and is stored in
the SQLite database `data/cocoa.db`. The app reads only from this database; the APIs
are called only by the update (button on the Data page, notice under the header, or
`python scripts/build_database.py`). Checked on 24.11.2026.

## Overview

| Data set | Source / API | Loader | DB table | Frequency | From | Unit |
|---|---|---|---|---|---|---|
| Cocoa futures CC=F | Yahoo Finance via `yfinance` | `cocoa_risk/sources/yahoo.py` | `prices` | trading day | 2000 | USD/t |
| Lindt & Sprüngli share (LISN.SW) | Yahoo Finance via `yfinance` | `yahoo.py` | `series_values` | trading day | 2000 | CHF |
| Barry Callebaut share (BARN.SW) | Yahoo Finance via `yfinance` | `yahoo.py` | `series_values` | trading day | 2000 | CHF |
| Rain, temperature, soil moisture at 6 locations | Open-Meteo Historical Weather API (ERA5) | `open_meteo.py` | `weather_daily` (+ view `weather_country_daily`) | daily | 1991 | mm, °C, m³/m³ |
| El Niño index RONI | NOAA Climate Prediction Center | `noaa.py` | `enso` | monthly (3-month seasons) | 1950 | °C anomaly |
| IMF cocoa price (PCOCOUSDM) | FRED, CSV without key | `fred.py` | `series_values` | monthly | 1992 | USD/t |
| USD/CHF (DEXSZUS) | FRED | `fred.py` | `series_values` | trading day | 2000 | CHF per USD |
| EUR/USD (DEXUSEU), GBP/USD (DEXUSUK) | FRED | `fred.py` | `series_values` | trading day | 2000 | USD per EUR / GBP |
| Brent crude oil (DCOILBRENTEU) | FRED | `fred.py` | `series_values` | trading day | 2000 | USD/barrel |
| Sugar (PSUGAISAUSDM), coffee (PCOFFOTMUSDM), palm oil (PPOILUSDM) | FRED (IMF primary commodity prices) | `fred.py` | `series_values` | monthly | 2000 | US cents/lb, USD/t |
| Cocoa: net position of funds | CFTC Commitments of Traders, Socrata API | `cftc.py` | `series_values` | weekly | 2010 | contracts |
| Global Supply Chain Pressure Index | Federal Reserve Bank of New York, Excel download | `gscpi.py` | `series_values` | monthly | 1998 | std. deviations |

Every series is described once in `cocoa_risk/catalog.py` (name, unit, link, reason,
publication lag). A new FRED or Yahoo series only needs one more entry there.

## Weather locations (decision D5)

| ID | Location | Country | Latitude | Longitude |
|---|---|---|---|---|
| civ_soubre | Soubré | Côte d'Ivoire | 5.79 | -6.61 |
| civ_daloa | Daloa | Côte d'Ivoire | 6.88 | -6.45 |
| civ_sanpedro | San-Pédro | Côte d'Ivoire | 4.75 | -6.64 |
| gha_kumasi | Kumasi | Ghana | 6.69 | -1.62 |
| gha_sefwi | Sefwi Wiawso | Ghana | 6.21 | -2.49 |
| gha_goaso | Goaso | Ghana | 6.80 | -2.52 |

Country values are the mean of the 3 locations. The "normal" weather is the mean of
the 30-day value on the same calendar day in 1991–2020 (WMO standard period, decision D4).
The values are ERA5 reanalysis, not weather station measurements.

## Findings while building the data layer (24.11.2026)

- **FRED** stalls requests that send a custom User-Agent but answers the default of
  the `requests` package within 0.3 s. `sources/http.py` therefore sends none.
- **Open-Meteo** limits requests per minute (HTTP 429 during the first full load).
  `sources/http.py` waits 61 s and tries again (max. 3 times). Recent days are
  available almost without delay; the update reloads the last 7 days in case they change.
- **NOAA RONI** is a text file with the columns SEAS, YR, ANOM. Each 3-month season is
  stored under its middle month (DJF → January). The value is published about one month
  after the season ends; `catalog.py` keeps this lag for a later model.
- **CC=F** switches to the next contract when the front contract expires, which can
  look like a price jump. Rule: in an expiry month (Mar, May, Jul, Sep, Dec) from the
  10th, a daily move above 4 rolling standard deviations (60 days), at most one per
  month. 5 days are flagged (2005-03-23, 2006-07-17, 2008-03-20, 2024-05-13,
  2024-09-16). Prices are never changed; the flag is only shown in the chart.
- **Cross-check CC=F vs IMF** (monthly means, since 2015): mean absolute difference
  3.5 %. Larger differences only in the extreme market of 2024/25 (up to 35 % in
  September 2024), when the front contract traded far above later ones.
- **GSCPI** is served as an old .xls file under the name .xlsx; it is read with
  `python-calamine`.
- **ICCO** (International Cocoa Organization) has no API; it is only cited in texts.
  Farmgate prices are only used as events on the price chart.

## Terms of use

FRED, NOAA, CFTC and the New York Fed publish public data. Open-Meteo is free for
non-commercial use (attribution: "Weather data by Open-Meteo.com", CC BY 4.0). Yahoo
Finance data is accessed through the unofficial `yfinance` package; it is used here
for a university project only. No website is scraped.

## References (APA 7)

Board of Governors of the Federal Reserve System. (2026). *Swiss francs to U.S. dollar spot exchange rate (DEXSZUS)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved November 24, 2026, from https://fred.stlouisfed.org/series/DEXSZUS

Commodity Futures Trading Commission. (2026). *Commitments of Traders: Legacy futures only, cocoa (ICE Futures U.S.)* [Data set]. Retrieved November 24, 2026, from https://publicreporting.cftc.gov/resource/6dca-aqww

Federal Reserve Bank of New York. (2026). *Global Supply Chain Pressure Index (GSCPI)* [Data set]. Retrieved November 24, 2026, from https://www.newyorkfed.org/research/policy/gscpi

International Monetary Fund. (2026). *Global price of cocoa (PCOCOUSDM)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved November 24, 2026, from https://fred.stlouisfed.org/series/PCOCOUSDM

NOAA Climate Prediction Center. (2026). *Relative Oceanic Niño Index (RONI)* [Data set]. Retrieved November 24, 2026, from https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt

Open-Meteo. (2026). *Historical weather API* [Data set, ERA5 reanalysis]. Retrieved November 24, 2026, from https://open-meteo.com/en/docs/historical-weather-api

U.S. Energy Information Administration. (2026). *Crude oil prices: Brent – Europe (DCOILBRENTEU)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved November 24, 2026, from https://fred.stlouisfed.org/series/DCOILBRENTEU

Yahoo Finance. (2026). *Cocoa futures (CC=F), Lindt & Sprüngli (LISN.SW), Barry Callebaut (BARN.SW)* [Data set]. Retrieved November 24, 2026, from https://finance.yahoo.com/quote/CC=F

The further FRED series (DEXUSEU, DEXUSUK, PSUGAISAUSDM, PCOFFOTMUSDM, PPOILUSDM) are
cited the same way with their own series ID and link.
