"""Read functions for the pages: every chart, table and key figure gets its data here.

The pages never write SQL and never call an API; they only call these functions.
That keeps the page code short and lets the design change without touching the data.
All functions read from the database (data/cocoa.db) only.

Results are cached with st.cache_data: Streamlit reruns the page script on every
click, and the cache avoids reading the same data again. After an update the cache
is cleared with clear_cache(), so the pages show the new data at once.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import numpy as np
import pandas as pd
import streamlit as st

from cocoa_risk import catalog, config, db
from cocoa_risk.sources.noaa import phase

# Weather variables the pages can choose (Supply & climate page).
WEATHER_VARIABLES = {
    "rain": ("precip_mm", "sum", "mm"),          # 30-day rain sum
    "temperature": ("temp_mean_c", "mean", "°C"),  # 30-day mean temperature
    "soil_moisture": ("soil_moisture", "mean", "m³/m³"),
}
COUNTRIES = {"CIV": "Côte d'Ivoire", "GHA": "Ghana"}
WINDOW_DAYS = 30  # weather is compared over the last 30 days, not single days
# Index values that swing around zero; "start = 100" makes no sense for them.
NOT_INDEXABLE = {"roni"}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def clear_cache() -> None:
    """Forget all cached results, e.g. after an update."""
    st.cache_data.clear()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _to_dates(df: pd.DataFrame, column: str = "date") -> pd.DataFrame:
    """SQLite stores dates as ISO text; turn the column into datetimes (in place)."""
    df[column] = pd.to_datetime(df[column])
    return df


# ---------- Cocoa price (Overview, Price, Supply, Compare, Procurement) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def fx_chf_per_usd() -> pd.Series:
    """Daily CHF per USD; holidays use the last known rate."""
    df = _to_dates(db.read("SELECT date, value FROM series_values WHERE series_id = ? ORDER BY date",
                           ("fx_chf_per_usd",)))
    return df.set_index("date")["value"]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def price(start: date | None = None, end: date | None = None, currency: str = "USD") -> pd.DataFrame:
    """Daily cocoa price CC=F, in USD or CHF per tonne.

    Args:
        start, end: Period (None = from the beginning / up to the newest day).
        currency: "USD" or "CHF". CHF = USD price x CHF per USD of the same day
            (or the last day before it with a rate).

    Returns:
        DataFrame with date, close, is_roll_jump.
    """
    # Prices in USD/t from the database.
    df = _to_dates(db.read("SELECT date, close, is_roll_jump FROM prices WHERE date BETWEEN ? AND ? "
                           "ORDER BY date", _period(start, end)))
    # CHF: multiply by the USD/CHF rate of the same or the last earlier day.
    if currency == "CHF" and not df.empty:
        fx = fx_chf_per_usd().rename("fx").reset_index()
        df = pd.merge_asof(df, fx, on="date", direction="backward")
        df["close"] = df["close"] * df["fx"]
        df = df.drop(columns="fx").dropna(subset=["close"])
    return df


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def close_on(day: date) -> tuple[date, float] | None:
    """Close of CC=F on a day, or on the last trading day before it (Procurement form).

    Returns:
        (trading day, close in USD/t), or None before the first price.
    """
    row = db.read("SELECT date, close FROM prices WHERE date <= ? ORDER BY date DESC LIMIT 1",
                  (day.isoformat(),))
    if row.empty:
        return None
    return date.fromisoformat(row["date"].iloc[0]), float(row["close"].iloc[0])


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def last_price_date() -> date | None:
    """Newest day with a cocoa price; every period ends there (state.period_range)."""
    newest = db.read("SELECT MAX(date) AS d FROM prices")["d"].iloc[0]
    return date.fromisoformat(newest) if newest else None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _period(start: date | None, end: date | None) -> tuple[str, str]:
    """Turn an optional period into two ISO strings for SQL BETWEEN."""
    return ((start or date(1900, 1, 1)).isoformat(), (end or date(2100, 1, 1)).isoformat())


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def price_vs_imf(start: date | None = None, end: date | None = None) -> pd.DataFrame:
    """Cross-check: monthly mean of CC=F next to the IMF cocoa price (R2-S3, chart 4).

    Returns:
        DataFrame with month, ccf_mean, imf, diff_pct (CC=F vs IMF in %).
    """
    # Monthly mean of the futures price against the IMF monthly price.
    p = price(start, end)
    if p.empty:
        return pd.DataFrame(columns=["month", "ccf_mean", "imf", "diff_pct"])
    monthly = p.set_index("date")["close"].resample("MS").mean().rename("ccf_mean")
    imf = _to_dates(db.read("SELECT date, value AS imf FROM series_values WHERE series_id = 'imf_cocoa'"))
    df = monthly.reset_index().rename(columns={"date": "month"}).merge(
        imf.rename(columns={"date": "month"}), on="month", how="inner")
    # Difference in % of the IMF price.
    df["diff_pct"] = (df["ccf_mean"] / df["imf"] - 1) * 100
    return df


# ---------- Weather (Overview, Supply & climate, Compare) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def _weather_with_norm(country: str, variable: str) -> pd.DataFrame:
    """30-day value, its normal for that time of year (1991-2020) and the anomaly, full history."""
    column, how, _unit = WEATHER_VARIABLES[variable]
    countries = list(COUNTRIES) if country == "both" else [country]
    marks = ",".join("?" * len(countries))
    raw = _to_dates(db.read(f"SELECT date, AVG({column}) AS v FROM weather_country_daily "
                            f"WHERE country IN ({marks}) GROUP BY date ORDER BY date",
                            tuple(countries)))
    s = raw.set_index("date")["v"].asfreq("D")
    rolling = s.rolling(WINDOW_DAYS, min_periods=WINDOW_DAYS - 2)
    value = rolling.sum() if how == "sum" else rolling.mean()
    df = value.rename("value").to_frame()
    # Normal = mean of the 30-day value on the same calendar day in 1991-2020 (decision D4).
    df["day"] = df.index.strftime("%m-%d")
    in_norm = (df.index >= config.NORM_START) & (df.index <= config.NORM_END)
    norm = df[in_norm].groupby("day")["value"].mean()
    # astype(float): with no weather data the mapped column would be text (pandas 3.1).
    df["norm"] = df["day"].map(norm).astype(float)
    if how == "sum":
        df["anomaly"] = (df["value"] / df["norm"] - 1) * 100   # rain: in % of normal
    else:
        df["anomaly"] = df["value"] - df["norm"]               # temperature, soil: difference
    return df.drop(columns="day").dropna(subset=["value"]).reset_index()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def weather(country: str = "both", variable: str = "rain",
            start: date | None = None, end: date | None = None) -> pd.DataFrame:
    """Weather of one country (or both) compared with the 1991-2020 normal (chart 2).

    Args:
        country: "CIV", "GHA" or "both".
        variable: "rain", "temperature" or "soil_moisture".

    Returns:
        DataFrame with date, value (30-day sum or mean), norm, anomaly
        (rain: % above/below normal; temperature and soil moisture: difference).
    """
    df = _weather_with_norm(country, variable)
    lo, hi = _period(start, end)
    return df[(df["date"] >= lo) & (df["date"] <= hi)].reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def weather_daily(country: str = "CIV") -> pd.DataFrame:
    """Daily rain and temperature of one country (mean of its 3 locations) or of both, since 1991.

    "both" is the mean of the two country means, as in weather().

    Returns:
        DataFrame indexed by date with precip_mm and temp_mean_c.
    """
    countries = list(COUNTRIES) if country == "both" else [country]
    marks = ",".join("?" * len(countries))
    df = _to_dates(db.read(f"SELECT date, AVG(precip_mm) AS precip_mm, "
                           f"AVG(temp_mean_c) AS temp_mean_c FROM weather_country_daily WHERE country IN ({marks}) "
                           f"GROUP BY date ORDER BY date", tuple(countries)))
    return df.set_index("date")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def weather_points() -> pd.DataFrame:
    """The 6 weather locations: point_id, name, country, lat, lon (table weather_points)."""
    return db.read("SELECT point_id, name, country, lat, lon FROM weather_points "
                   "ORDER BY country, lat")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def weather_points_daily() -> pd.DataFrame:
    """Daily rain and temperature of every location since 1991 (for the table of locations)."""
    return _to_dates(db.read("SELECT date, point_id, precip_mm, temp_mean_c FROM weather_daily "
                             "ORDER BY point_id, date"))


# ---------- El Niño (Overview, Supply & climate) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def enso(start: date | None = None, end: date | None = None) -> pd.DataFrame:
    """Monthly RONI with its phase (El Niño / Neutral / La Niña)."""
    df = _to_dates(db.read("SELECT month, season, roni FROM enso WHERE month BETWEEN ? AND ? "
                           "ORDER BY month", _period(start, end)), "month")
    df["phase"] = df["roni"].map(phase)
    return df


# ---------- Compare page ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _one_series(series_id: str) -> pd.Series:
    """Any series by its ID as a date-indexed Series (used by series() and correlations())."""
    # Series with their own table or calculation first, then the generic table.
    if series_id == "cocoa_close":
        p = price()
        return p.set_index("date")["close"].rename(series_id)
    if series_id == "roni":
        e = enso()
        return e.set_index("month")["roni"].rename(series_id)
    if series_id.startswith("rain_"):  # rain_CIV, rain_GHA: 30-day rain sum
        w = _weather_with_norm(series_id.split("_", 1)[1].upper(), "rain")
        return w.set_index("date")["value"].rename(series_id)
    df = _to_dates(db.read("SELECT date, value FROM series_values WHERE series_id = ? ORDER BY date",
                           (series_id,)))
    return df.set_index("date")["value"].rename(series_id)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _frequency(series_id: str) -> str:
    """Frequency code of any series ID ("B", "D", "W" or "M")."""
    if series_id.startswith("rain_"):
        return "D"
    return catalog.SERIES_BY_ID[series_id].frequency


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def series_label(series_id: str) -> str:
    """Name with unit, e.g. "USD/CHF [CHF per USD]", used as column name in exports."""
    if series_id.startswith("rain_"):
        return f"{compare_choices()[series_id]} [mm]"
    s = catalog.SERIES_BY_ID[series_id]
    return f"{s.name} [{s.unit}]"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def compare_choices() -> dict[str, str]:
    """All series that can be compared with cocoa: ID -> display name."""
    choices = {"cocoa_close": catalog.SERIES_BY_ID["cocoa_close"].name,
               "rain_CIV": "Rain Côte d'Ivoire (30 days)", "rain_GHA": "Rain Ghana (30 days)",
               "roni": catalog.SERIES_BY_ID["roni"].name}
    for s in catalog.SERIES:
        if s.table == "series_values" and s.series_id != "imf_cocoa":
            choices[s.series_id] = s.name
    return choices


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _rain_anomaly_mm(country: str) -> pd.Series:
    """30-day rain minus its 1991-2020 normal for the same days, in mm (Compare, decision C2).

    In % of normal the values explode in the dry season, when the normal is close to 0 mm.
    """
    w = _weather_with_norm(country, "rain")
    return (w["value"] - w["norm"]).set_axis(w["date"]).rename(f"rain_{country}")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _compare_series(series_id: str) -> pd.Series:
    """Daily series for the Compare page: like _one_series, but rain as mm vs. normal."""
    if series_id.startswith("rain_"):
        return _rain_anomaly_mm(series_id.split("_", 1)[1].upper())
    return _one_series(series_id)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def _align(ids: tuple[str, ...], parts: list[pd.Series], start: date | None,
           end: date | None) -> pd.DataFrame:
    """Several series on the trading days of the daily ones, weekly/monthly values carried forward."""
    wide = pd.concat(parts, axis=1, sort=True).ffill()
    # Rows only on days of the daily series: a monthly value dated on the 1st must not
    # add holidays (e.g. 1 January) with a copied cocoa price.
    daily = [p.index for i, p in zip(ids, parts) if _frequency(i) in ("B", "D")]
    if daily:
        days = daily[0]
        for more in daily[1:]:
            days = days.union(more)
        wide = wide[wide.index.isin(days)]
    lo, hi = _period(start, end)
    wide = wide[(wide.index >= lo) & (wide.index <= hi)]
    # Keep weekdays only: markets are closed on weekends.
    return wide[wide.index.day_of_week < 5]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def compare_daily(ids: tuple[str, ...], start: date | None = None,
                  end: date | None = None) -> pd.DataFrame:
    """Cocoa and the chosen series on one daily time axis, absolute values (chart 3, CSV).

    Rain is the 30-day sum minus its normal in mm (decision C2). Indexing to 100 is
    done in compare_logic.index_to_100.

    Returns:
        DataFrame indexed by date, one column per series (cocoa_close first).
    """
    ids = ("cocoa_close",) + tuple(i for i in ids if i != "cocoa_close")
    wide = _align(ids, [_compare_series(i) for i in ids], start, end)
    # Only days on which cocoa traded: the chart is about the cocoa price.
    return wide.dropna(subset=["cocoa_close"])


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def compare_monthly() -> pd.DataFrame:
    """Monthly means of cocoa and all 14 comparison series, complete months only, whole history.

    Rain is the monthly rain sum minus the mean of the same calendar month in
    1991-2020, in mm (decision C2). The running month is left out (decision C3):
    it ends with the month before the newest cocoa price, unless that price is from
    the last trading day of its month.

    Returns:
        DataFrame indexed by month (first day), one column per series.
    """
    cols = {}
    # One monthly column per series of the Compare page.
    for sid in config.COMPARE_IDS:
        if sid.startswith("rain_"):
            country = sid.split("_", 1)[1].upper()
            daily = weather_daily(country)["precip_mm"]
            if daily.dropna().empty:
                cols[sid] = pd.Series(dtype=float)
                continue
            # Rain: monthly total (only months with at least 28 days) minus the 1991-2020 normal.
            grouped = daily.resample("MS")
            total = grouped.sum(min_count=1)[grouped.count() >= 28]
            in_norm = (total.index >= config.NORM_START) & (total.index <= config.NORM_END)
            norm = total[in_norm].groupby(total[in_norm].index.month).mean()
            cols[sid] = total - total.index.month.map(norm).to_numpy()
        else:
            cols[sid] = _one_series(sid).resample("MS").mean()
    # Only complete months, so a running month does not distort the comparison.
    wide = pd.DataFrame(cols)
    last = last_price_date()
    if last is None:
        return wide.iloc[0:0]
    last_ts = pd.Timestamp(last)
    cutoff = last_ts.to_period("M").to_timestamp()
    if last_ts == last_ts + pd.offsets.BMonthEnd(0):  # last trading day: month complete
        cutoff = cutoff + pd.offsets.MonthBegin(1)
    return wide[wide.index < cutoff]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def series(ids: tuple[str, ...], start: date | None = None, end: date | None = None,
           mode: str = "absolute") -> pd.DataFrame:
    """Several series on one time axis (chart 3, CSV export).

    Monthly and weekly values are carried forward to the following days, so all
    series can be shown together. In mode "index" every series starts at 100 on the
    first day of the period; El Niño and series with zero or negative values
    cannot be indexed and stay absolute (listed in df.attrs["not_indexed"]).

    Args:
        ids: Series IDs (a tuple, so the result can be cached).
        mode: "absolute" or "index".

    Returns:
        Wide DataFrame: date plus one column per series.
    """
    if not ids:
        return pd.DataFrame(columns=["date"])
    wide = _align(ids, [_one_series(i) for i in ids], start, end)
    # Index view: each series divided by its first value; others stay in their unit.
    not_indexed = []
    if mode == "index" and not wide.empty:
        for col in wide.columns:
            first = wide[col].dropna()
            if col in NOT_INDEXABLE or first.empty or (first <= 0).any():
                not_indexed.append(col)
                continue
            wide[col] = wide[col] / first.iloc[0] * 100
    out = wide.reset_index(names="date")
    out.attrs["not_indexed"] = not_indexed
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def correlations(ids: tuple[str, ...], start: date | None = None, end: date | None = None,
                 basis: str = "changes") -> pd.DataFrame:
    """Correlation of each series with the cocoa price, on monthly averages.

    Monthly averages are used because the series come in different frequencies.
    basis "changes" correlates month-to-month changes (in %, for RONI and rain the
    difference), basis "levels" the values themselves.

    Returns:
        DataFrame with series_id, name, correlation, months.
    """
    names = compare_choices()
    # Monthly mean of cocoa against each chosen series in the period.
    cocoa = _one_series("cocoa_close").resample("MS").mean()
    rows = []
    for sid in ids:
        if sid == "cocoa_close":
            continue
        other = _one_series(sid).resample("MS").mean()
        pair = pd.concat([cocoa.rename("a"), other.rename("b")], axis=1).dropna()
        lo, hi = _period(start, end)
        pair = pair[(pair.index >= lo) & (pair.index <= hi)]
        # Basis "changes": % changes, or plain differences for series that can be negative.
        if basis == "changes":
            a = pair["a"].pct_change()
            b = pair["b"].diff() if (pair["b"] <= 0).any() else pair["b"].pct_change()
            pair = pd.concat([a, b], axis=1).dropna()
            pair.columns = ["a", "b"]
        corr = pair["a"].corr(pair["b"]) if len(pair) >= 3 else np.nan
        rows.append({"series_id": sid, "name": names.get(sid, sid),
                     "correlation": corr, "months": len(pair)})
    return pd.DataFrame(rows, columns=["series_id", "name", "correlation", "months"])


# ---------- Overview: key figures ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def kpis(currency: str = "USD") -> dict:
    """Key figures for the Overview page (R3-S7), all computed from the newest data.

    Returns:
        Dict with price, price_date, change_1m_pct, rain_anomaly (per country, % vs
        normal over the last 30 days), rain_date, roni, roni_season, roni_month,
        roni_phase, chf_per_usd, fx_date. A value is None if its data is missing.
    """
    out: dict = {}
    # Last price and change over one month.
    p = price(currency=currency)
    if not p.empty:
        last = p.iloc[-1]
        out["price"], out["price_date"] = float(last["close"]), last["date"].date()
        month_ago = p[p["date"] <= last["date"] - pd.DateOffset(months=1)]
        out["change_1m_pct"] = (float(last["close"] / month_ago.iloc[-1]["close"] - 1) * 100
                                if not month_ago.empty else None)
    # Rain vs. normal for each country.
    out["rain_anomaly"] = {}
    for code in COUNTRIES:
        w = _weather_with_norm(code, "rain")
        if not w.empty:
            out["rain_anomaly"][code] = float(w.iloc[-1]["anomaly"])
            out["rain_date"] = w.iloc[-1]["date"].date()
    # Newest El Niño value and the latest exchange rate.
    e = enso()
    if not e.empty:
        last = e.iloc[-1]
        out.update(roni=float(last["roni"]), roni_season=last["season"],
                   roni_month=last["month"].date(), roni_phase=last["phase"])
    fx = fx_chf_per_usd()
    if not fx.empty:
        out["chf_per_usd"], out["fx_date"] = float(fx.iloc[-1]), fx.index[-1].date()
    return out


# ---------- Data page ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def data_overview() -> pd.DataFrame:
    """One row per series: period, newest date, rows, longest gap, last update status (R2-S7).

    Cached (it reads about 80,000 weather dates); clear_cache() after an update.
    """
    # Latest update result per source.
    log = db.read("SELECT source, status, run_at, message FROM update_log "
                  "WHERE id IN (SELECT MAX(id) FROM update_log GROUP BY source)")
    log = log.set_index("source")
    rows = []
    # Per catalog series: dates from its table, then first/last date, rows and gaps.
    for s in catalog.SERIES:
        if s.table == "series_values":
            dates = db.read("SELECT date FROM series_values WHERE series_id = ? ORDER BY date",
                            (s.series_id,))["date"]
        elif s.table == "enso":
            dates = db.read("SELECT month AS date FROM enso ORDER BY month")["date"]
        elif s.table == "weather_daily":
            dates = db.read("SELECT DISTINCT date FROM weather_daily ORDER BY date")["date"]
        else:
            dates = db.read(f"SELECT date FROM {s.table} ORDER BY date")["date"]
        d = pd.to_datetime(dates)
        entry = log.loc[s.series_id] if s.series_id in log.index else None
        rows.append({
            "series_id": s.series_id, "name": s.name, "source": s.provider, "unit": s.unit,
            "frequency": {"B": "trading day", "D": "daily", "W": "weekly", "M": "monthly"}[s.frequency],
            "first": d.min().date() if len(d) else None,
            "last": d.max().date() if len(d) else None,
            # Weather: one row per day and location, like the database (6 per day).
            "rows": (int(db.read("SELECT COUNT(*) AS n FROM weather_daily")["n"].iloc[0])
                     if s.table == "weather_daily" else len(d)),
            "longest_gap_days": int(d.diff().dt.days.max()) if len(d) > 1 else None,
            "status": entry["status"] if entry is not None else "not loaded yet",
            "last_update": entry["run_at"] if entry is not None else None,
            "message": entry["message"] if entry is not None else "",
            "link": s.source_url,
            "category": s.category, "freq_code": s.frequency,
            "publication_lag_days": s.publication_lag_days,
            "pages": catalog.SERIES_PAGES.get(s.series_id, ()),
        })
    return pd.DataFrame(rows)


TABLES: tuple[str, ...] = ("prices", "weather_daily", "enso", "series_values")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def db_summary() -> dict:
    """Size of the database for the pipeline on the Data page (R2-S4).

    Returns:
        Dict with rows per data table, rows (total), series (in the catalog),
        first and last (oldest and newest date of any value, or None) and size_mb.
    """
    per_table, firsts, lasts = {}, [], []
    # Rows and date range of every table, plus the file size.
    for table in TABLES:
        col = "month" if table == "enso" else "date"
        r = db.read(f"SELECT COUNT(*) AS n, MIN({col}) AS lo, MAX({col}) AS hi FROM {table}")
        per_table[table] = int(r["n"].iloc[0])
        if r["lo"].iloc[0]:
            firsts.append(r["lo"].iloc[0])
            lasts.append(r["hi"].iloc[0])
    path = db._db_path()
    return {"tables": per_table, "rows": sum(per_table.values()), "series": len(catalog.SERIES),
            "first": date.fromisoformat(min(firsts)) if firsts else None,
            "last": date.fromisoformat(max(lasts)) if lasts else None,
            "size_mb": path.stat().st_size / 1e6 if path.exists() else 0.0}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def last_update_run() -> dict:
    """Latest log entry per series and the number of all checks so far (not cached, small).

    Returns:
        Dict with rows (DataFrame source, run_at, rows_added, status, message; one per
        series that was ever updated) and checks, errors (all log entries / not ok).
    """
    rows = db.read("SELECT source, run_at, rows_added, status, message FROM update_log "
                   "WHERE id IN (SELECT MAX(id) FROM update_log GROUP BY source)")
    counts = db.read("SELECT COUNT(*) AS n, SUM(status != 'ok') AS bad FROM update_log")
    return {"rows": rows, "checks": int(counts["n"].iloc[0]),
            "errors": int(counts["bad"].iloc[0] or 0)}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def series_recent(series_id: str, years: int = 5) -> pd.Series:
    """Monthly means of one series over its last `years` years (mini line on the Data page).

    Weather = monthly rain in mm, mean of the 6 locations; El Niño = RONI.
    """
    # Each kind of series has its own table and monthly aggregation.
    if series_id == "weather":
        df = db.read("SELECT date, AVG(precip_mm) AS v FROM weather_daily GROUP BY date")
        how = "sum"
    elif series_id == "roni":
        df = db.read("SELECT month AS date, roni AS v FROM enso")
        how = "mean"
    elif series_id == "cocoa_close":
        df = db.read("SELECT date, close AS v FROM prices")
        how = "mean"
    else:
        df = db.read("SELECT date, value AS v FROM series_values WHERE series_id = ?",
                     (series_id,))
        how = "mean"
    if df.empty:
        return pd.Series(dtype=float)
    # Last `years` years as monthly values.
    s = df.assign(date=pd.to_datetime(df["date"])).set_index("date")["v"].sort_index()
    s = s[s.index > s.index.max() - pd.DateOffset(years=years)]
    m = s.resample("MS").sum() if how == "sum" else s.resample("MS").mean()
    return m.dropna()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def freshness() -> dict:
    """How old the data is: last successful update and its age in days (R2-S5, notice in app.py).

    Returns:
        Dict with last_update (datetime in UTC or None), age_days (int or None),
        is_stale (True if older than config.STALE_AFTER_DAYS or never updated).
    """
    last = db.last_update("ok")
    if last is None:
        return {"last_update": None, "age_days": None, "is_stale": True}
    when = datetime.fromisoformat(last)
    age = (datetime.now(timezone.utc) - when).days
    return {"last_update": when, "age_days": age, "is_stale": age >= config.STALE_AFTER_DAYS}


# ---------- Purchase decisions (Procurement, markers on the price chart) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
def purchases() -> pd.DataFrame:
    """All saved purchase decisions, newest first."""
    df = db.read("SELECT id, purchase_date, quantity_t, price_usd_t, note FROM purchases "
                 "ORDER BY purchase_date DESC, id DESC")
    return _to_dates(df, "purchase_date")


# ---------- Model page and Procurement hint (R5) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_queries.py + test_app.py
@st.cache_data(show_spinner=False)
def model_results() -> dict:
    """Train and test the own model once per data state (cocoa_risk/model_logic.py).

    Takes about 10 s; the result stays cached until the next update clears the cache
    (clear_cache), so the model is retrained automatically on new data (R5-S7).
    Returns {} if there is too little data.
    """
    from cocoa_risk import model_logic  # imported here: scikit-learn loads only when needed

    # Rain per country and day, then all model inputs in one object.
    rain = db.read("SELECT w.date, p.country, AVG(w.precip_mm) AS precip_mm FROM weather_daily w "
                   "JOIN weather_points p USING (point_id) GROUP BY w.date, p.country ORDER BY w.date")
    inputs = model_logic.Inputs(
        prices=price(), rain=_to_dates(rain), enso=enso()[["month", "roni"]],
        cftc=_one_series("cftc_net_noncomm"), fx=fx_chf_per_usd(), gscpi=_one_series("gscpi"))
    return model_logic.run(inputs)
