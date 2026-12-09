"""Smoke test for every data source of the Cocoa Price Risk Tool (step 0 of the data layer plan).

Asks each API once and prints, per source: reachable yes/no, first and last date,
number of rows and a short note. A small sample of every answer is saved under
tests/fixtures/, so the later unit tests can run without internet.

This is test code only: it does not touch the app or the database.
Run from the folder "Cacao Application":  python scripts/smoke_test_sources.py

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import io
import json
import sys
import traceback
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
FIXTURES = BASE_DIR / "tests" / "fixtures"
# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
FIXTURES.mkdir(parents=True, exist_ok=True)

TIMEOUT = 30  # seconds per request
TODAY = date.today()

results: list[dict] = []


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def report(source: str, ok: bool, first=None, last=None, rows: int = 0, note: str = "") -> None:
    """Store and print the result of one source."""
    row = {"source": source, "ok": "yes" if ok else "NO", "first": str(first or ""),
           "last": str(last or ""), "rows": rows, "note": note}
    results.append(row)
    print(f"[{'OK ' if ok else 'ERR'}] {source:<32} {row['first']:>10} .. {row['last']:<10} "
          f"rows={rows:<7} {note}", flush=True)


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def get(url: str, **params) -> requests.Response:
    """GET with timeout and a clear error for HTTP status codes >= 400."""
    response = requests.get(url, params=params or None, timeout=TIMEOUT)
    response.raise_for_status()
    return response


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def run(source: str, func) -> None:
    """Run one check; any exception becomes an error line instead of a crash."""
    try:
        func()
    except Exception as exc:  # noqa: BLE001 - a smoke test must never stop early
        report(source, False, note=f"{type(exc).__name__}: {str(exc)[:150]}")
        traceback.print_exc(limit=1, file=sys.stdout)


# ---------- FRED (CSV without API key) ----------
FRED_IDS = {
    "PCOCOUSDM": "IMF cocoa price, monthly",
    "DEXSZUS": "CHF per USD, daily",
    "DCOILBRENTEU": "Brent, daily",
    "PSUGAISAUSDM": "Sugar, monthly",
    "DEXUSEU": "USD per EUR, daily",
    "DEXUSUK": "USD per GBP, daily",
    "PCOFFOTMUSDM": "Coffee, monthly",
    "PPOILUSDM": "Palm oil, monthly",
}


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_fred(series_id: str, label: str) -> None:
    """Download one FRED series as CSV, save the head as a test fixture, report its range."""
    # Download, keep the first 40 lines as a test fixture, then report the range.
    text = get("https://fred.stlouisfed.org/graph/fredgraph.csv", id=series_id).text
    (FIXTURES / f"fred_{series_id}.csv").write_text("\n".join(text.splitlines()[:40]) + "\n")
    df = pd.read_csv(io.StringIO(text))
    df.columns = ["date", "value"]
    df["value"] = pd.to_numeric(df["value"], errors="coerce")  # "." marks holidays
    df = df.dropna()
    report(f"FRED {series_id}", True, df["date"].iloc[0], df["date"].iloc[-1], len(df),
           f"{label}; last value {df['value'].iloc[-1]}")


# ---------- yfinance ----------
# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_yahoo(ticker: str, label: str) -> None:
    """Load the daily history of a ticker through yfinance and save the first rows as a fixture."""
    import yfinance as yf

    # Full history since 2000; the first 30 rows become a test fixture.
    hist = yf.Ticker(ticker).history(start="2000-01-01", interval="1d", auto_adjust=False)
    if hist.empty:
        raise ValueError("empty answer")
    hist.head(30).to_csv(FIXTURES / f"yahoo_{ticker.replace('=', '_').replace('.', '_')}.csv")
    hist.index = hist.index.tz_localize(None)
    report(f"yfinance {ticker}", True, hist.index[0].date(), hist.index[-1].date(), len(hist),
           f"{label}; last close {hist['Close'].iloc[-1]:.2f}; max {hist['Close'].max():.0f} "
           f"on {hist['Close'].idxmax().date()}")


# ---------- Open-Meteo ----------
METEO_URL = "https://archive-api.open-meteo.com/v1/archive"
POINTS = {  # name: (lat, lon)
    "Soubre": (5.79, -6.61), "Daloa": (6.88, -6.45), "San-Pedro": (4.75, -6.64),
    "Kumasi": (6.69, -1.62), "Sefwi Wiawso": (6.21, -2.49), "Goaso": (6.80, -2.52),
}


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_open_meteo() -> None:
    """Ask Open-Meteo for the last 60 days at all weather points in one request."""
    # All six locations in one request for the last 60 days.
    lats = ",".join(str(p[0]) for p in POINTS.values())
    lons = ",".join(str(p[1]) for p in POINTS.values())
    start = (TODAY - timedelta(days=60)).isoformat()
    data = get(METEO_URL, latitude=lats, longitude=lons, start_date=start,
               end_date=TODAY.isoformat(), daily="precipitation_sum,temperature_2m_mean",
               timezone="GMT").json()
    (FIXTURES / "open_meteo_daily.json").write_text(json.dumps(data)[:20000])
    # Report the range of the first location; the newest days are still empty.
    first = data[0]["daily"]
    rain = pd.Series(first["precipitation_sum"], index=first["time"])
    valid = rain.dropna()
    report("Open-Meteo rain+temp (6 pts)", True, valid.index[0], valid.index[-1],
           len(valid) * len(data),
           f"{len(data)} points in one call; last {len(rain) - len(valid)} days still empty (delay)")


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_open_meteo_history() -> None:
    """Long history for the 1991-2020 norm: one point, one block of 10 years."""
    data = get(METEO_URL, latitude=5.79, longitude=-6.61, start_date="1991-01-01",
               end_date="2000-12-31", daily="precipitation_sum", timezone="GMT").json()
    rain = pd.Series(data["daily"]["precipitation_sum"]).dropna()
    report("Open-Meteo 1991-2000 block", True, data["daily"]["time"][0],
           data["daily"]["time"][-1], len(rain), "10-year block works for the norm")


# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_soil_moisture() -> None:
    """Soil moisture: try daily first, then hourly."""
    # Try daily soil moisture first; if it is missing, fall back to hourly values.
    start = (TODAY - timedelta(days=30)).isoformat()
    end = (TODAY - timedelta(days=7)).isoformat()
    try:
        data = get(METEO_URL, latitude=5.79, longitude=-6.61, start_date=start, end_date=end,
                   daily="soil_moisture_0_to_7cm_mean", timezone="GMT").json()
        values = pd.Series(data["daily"]["soil_moisture_0_to_7cm_mean"]).dropna()
        if values.empty:
            raise ValueError("daily soil moisture empty")
        report("Open-Meteo soil moisture", True, start, end, len(values), "available DAILY")
    except Exception as exc:  # noqa: BLE001
        data = get(METEO_URL, latitude=5.79, longitude=-6.61, start_date=start, end_date=end,
                   hourly="soil_moisture_0_to_7cm", timezone="GMT").json()
        values = pd.Series(data["hourly"]["soil_moisture_0_to_7cm"]).dropna()
        report("Open-Meteo soil moisture", True, start, end, len(values),
               f"only HOURLY (daily failed: {str(exc)[:60]})")


# ---------- NOAA RONI ----------
# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_roni() -> None:
    """Read NOAA's RONI text file and keep its first and last lines as a fixture."""
    text = get("https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt").text
    lines = text.strip().splitlines()
    (FIXTURES / "noaa_roni.txt").write_text("\n".join(lines[:5] + lines[-10:]) + "\n")
    df = pd.read_csv(io.StringIO(text), sep=r"\s+")
    report("NOAA RONI", True, f"{df.iloc[0, 0]} {df.iloc[0, 1]}", f"{df.iloc[-1, 0]} {df.iloc[-1, 1]}",
           len(df), f"columns {list(df.columns)}; last value {df.iloc[-1, -1]}")


# ---------- CFTC (round 2) ----------
# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_cftc() -> None:
    """Query the CFTC Socrata API for the cocoa contract (code 073732)."""
    # Cocoa contract 073732, newest reports first.
    rows = get("https://publicreporting.cftc.gov/resource/6dca-aqww.json",
               **{"cftc_contract_market_code": "073732",
                  "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": "2000"}).json()
    if not rows:
        raise ValueError("no rows for contract code 073732")
    (FIXTURES / "cftc_cocoa.json").write_text(json.dumps(rows[:5], indent=1))
    dates = sorted(r["report_date_as_yyyy_mm_dd"][:10] for r in rows)
    report("CFTC cocoa COT", True, dates[0], dates[-1], len(rows),
           f"market: {rows[0].get('market_and_exchange_names', '?')}")


# ---------- NY Fed GSCPI (round 2) ----------
# GenAI: generated (Claude) from team spec; run and checked by the team on a team member's Mac
def check_gscpi() -> None:
    """Download the GSCPI Excel file of the NY Fed and list its sheets."""
    # Excel file of the index; stored as a fixture and read with calamine.
    url = ("https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/"
           "downloads/gscpi_data.xlsx")
    content = get(url).content
    (FIXTURES / "gscpi_data.xlsx").write_bytes(content)
    sheets = pd.read_excel(io.BytesIO(content), sheet_name=None, engine="calamine")
    names = list(sheets)
    report("NY Fed GSCPI", True, rows=sum(len(s) for s in sheets.values()),
           note=f"sheets: {names[:4]}")


if __name__ == "__main__":
    print(f"Python {sys.version.split()[0]} · pandas {pd.__version__} · today {TODAY}\n")
    for sid, label in FRED_IDS.items():
        run(f"FRED {sid}", lambda s=sid, l=label: check_fred(s, l))
    for ticker, label in {"CC=F": "cocoa future", "LISN.SW": "Lindt", "BARN.SW": "Barry Callebaut"}.items():
        run(f"yfinance {ticker}", lambda t=ticker, l=label: check_yahoo(t, l))
    run("Open-Meteo rain+temp (6 pts)", check_open_meteo)
    run("Open-Meteo 1991-2000 block", check_open_meteo_history)
    run("Open-Meteo soil moisture", check_soil_moisture)
    run("NOAA RONI", check_roni)
    run("CFTC cocoa COT", check_cftc)
    run("NY Fed GSCPI", check_gscpi)

    summary = pd.DataFrame(results)
    out = BASE_DIR / "scripts" / "smoke_test_result.csv"
    summary.to_csv(out, index=False)
    print(f"\n{(summary['ok'] == 'yes').sum()} of {len(summary)} sources OK. Result saved to {out}")
