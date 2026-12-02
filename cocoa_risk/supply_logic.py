"""Calculations behind the Supply & climate page (views/supply.py), without any Streamlit code.

Weather is always compared with the WMO normal period 1991–2020 (config.NORM_START,
config.NORM_END), with the same method as queries.weather(): the Overview page and
this page therefore show the same numbers. All values come from the database; the
ICCO harvest figures come from facts.py.

Stories: R1-S1 (concentration risk), R2 (weather, El Niño), R3-S2 (chart 2),
R3-S7 (key figures), R3-S8 (computed sentences).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd

from cocoa_risk import config, facts

# variable -> (column in weather_daily, how a period is summarised, unit)
VARIABLES: dict[str, tuple[str, str, str]] = {
    "rain": ("precip_mm", "sum", "mm"),
    "temperature": ("temp_mean_c", "mean", "°C"),
}
NORM_FIRST, NORM_LAST = int(config.NORM_START[:4]), int(config.NORM_END[:4])
WINDOW_DAYS: int = 30
RAIN_BAND: float = 10.0   # rain within ±10 % of normal counts as normal
TEMP_BAND: float = 0.5    # temperature within ±0.5 °C counts as normal
MONTHS: tuple[str, ...] = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
                           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def anomaly(value: float, norm: float, variable: str) -> float:
    """Rain: % above (+) or below (−) normal. Temperature: difference in °C."""
    if variable == "rain":
        return (value / norm - 1) * 100 if norm else np.nan
    return value - norm


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def label(value: float, variable: str) -> str:
    """Word for a deviation from normal: "Drier", "Wetter", "Warmer", "Cooler" or "Normal"."""
    if variable == "rain":
        return "Drier" if value <= -RAIN_BAND else "Wetter" if value >= RAIN_BAND else "Normal"
    return "Warmer" if value >= TEMP_BAND else "Cooler" if value <= -TEMP_BAND else "Normal"


# ---------- Month by month ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def monthly_anomaly(daily: pd.Series, variable: str) -> pd.DataFrame:
    """Every month against the same month in 1991–2020.

    The newest month is usually still running. It is compared with the normal up
    to the same day of the month (decision S5), so a month with 24 of 30 days is
    not called dry just because days are missing.

    Args:
        daily: Daily values of one variable, date-indexed, sorted.
        variable: "rain" (monthly sum) or "temperature" (monthly mean).

    Returns:
        DataFrame with month, value, norm, anomaly, partial (bool) and days.
    """
    cols = ["month", "value", "norm", "anomaly", "partial", "days"]
    # Monthly sums (rain) or means (temperature) of all days with data.
    s = daily.dropna()
    if s.empty:
        return pd.DataFrame(columns=cols)
    how = VARIABLES[variable][1]
    grouped = s.resample("MS")
    table = pd.DataFrame({"value": grouped.sum() if how == "sum" else grouped.mean(),
                          "days": grouped.count()})
    table = table[table["days"] > 0]
    # Normal = mean of the same calendar month over the norm years.
    in_norm = (table.index.year >= NORM_FIRST) & (table.index.year <= NORM_LAST)
    norm = table[in_norm].groupby(table[in_norm].index.month)["value"].mean()
    table["norm"] = table.index.month.map(norm).astype(float)
    table["partial"] = False
    last = s.index[-1]
    if last.day < last.days_in_month:
        # Normal of the running month only up to the same day of the month.
        part = s[(s.index.day <= last.day) & (s.index.month == last.month)
                 & (s.index.year >= NORM_FIRST) & (s.index.year <= NORM_LAST)]
        by_year = part.groupby(part.index.year)
        partial_norm = (by_year.sum() if how == "sum" else by_year.mean()).mean()
        key = last.to_period("M").to_timestamp()
        table.loc[key, "norm"] = float(partial_norm) if not part.empty else np.nan
        table.loc[key, "partial"] = True
    # Deviation from normal per month; months without a normal are dropped.
    table["anomaly"] = [anomaly(v, n, variable) for v, n in zip(table["value"], table["norm"])]
    table = table.dropna(subset=["norm"])
    return table.reset_index(names="month")[cols]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def heatmap_table(monthly: pd.DataFrame, first_year: int, last_year: int) -> pd.DataFrame:
    """Year x month table of monthly anomalies (rows = years, oldest first)."""
    m = monthly[(monthly["month"].dt.year >= first_year) & (monthly["month"].dt.year <= last_year)]
    table = m.assign(year=m["month"].dt.year, m=m["month"].dt.month).pivot(
        index="year", columns="m", values="anomaly")
    table = table.reindex(index=range(first_year, last_year + 1), columns=range(1, 13))
    table.columns = list(MONTHS)
    return table


# ---------- Season against the normal band ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def _day_key(index: pd.DatetimeIndex) -> np.ndarray:
    """Day of a 365-day year (1 … 365); 29 February is dropped (returns 0 for it)."""
    no_leap = pd.to_datetime({"year": 2001, "month": index.month,
                              "day": np.where((index.month == 2) & (index.day == 29), 28,
                                              index.day)})
    key = no_leap.dt.day_of_year.to_numpy().copy()
    key[(index.month == 2) & (index.day == 29)] = 0
    return key


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def season_profile(daily: pd.Series, variable: str, year: int) -> pd.Series:
    """One year from 1 January: running total of rain, or 7-day mean temperature.

    Returns:
        Series indexed by day of a 365-day year (1 … 365); empty if the year has no data.
    """
    # Days of one year, indexed by day of the year (same key in every year).
    s = daily[daily.index.year == year].dropna()
    if s.empty:
        return pd.Series(dtype=float)
    keys = _day_key(s.index)
    s = pd.Series(s.to_numpy(), index=keys)
    s = s[s.index > 0]  # no 29 February
    # Rain adds up since 1 January; temperature is smoothed over 7 days.
    if VARIABLES[variable][1] == "sum":
        return s.cumsum()
    return s.rolling(7, min_periods=4).mean().dropna()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def normal_band(daily: pd.Series, variable: str, lo: float = 10, hi: float = 90) -> pd.DataFrame:
    """Mean and normal range (percentiles) of the season profile over 1991–2020.

    Returns:
        DataFrame indexed by day (1 … 365) with mean, low (P10) and high (P90).
    """
    profiles = [season_profile(daily, variable, y) for y in range(NORM_FIRST, NORM_LAST + 1)]
    profiles = [p for p in profiles if not p.empty]
    if not profiles:
        return pd.DataFrame(columns=["mean", "low", "high"])
    wide = pd.concat(profiles, axis=1)
    return pd.DataFrame({"mean": wide.mean(axis=1), "low": wide.quantile(lo / 100, axis=1),
                         "high": wide.quantile(hi / 100, axis=1)})


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def day_to_date(day: int, year: int = 2001) -> pd.Timestamp:
    """Day of a 365-day year to a date in a year without 29 February (for the chart axis)."""
    return pd.Timestamp(year, 1, 1) + pd.Timedelta(days=int(day) - 1)


# ---------- The six locations ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def points_last30(points_daily: pd.DataFrame, points: pd.DataFrame) -> pd.DataFrame:
    """Rain and temperature of the last 30 days per location, against 1991–2020.

    Same method as queries.weather(): 30-day sum (rain) or mean (temperature)
    compared with the mean of the same 30 days in 1991–2020.

    Returns:
        DataFrame with point_id, name, country, lat, lon, rain_mm, rain_norm,
        rain_pct, temp_c, temp_diff, last_date.
    """
    rows = []
    # One row per location with its last 30 days against the normal.
    for _, p in points.iterrows():
        d = points_daily[points_daily["point_id"] == p["point_id"]].set_index("date").asfreq("D")
        if d.empty:
            continue
        out = {"point_id": p["point_id"], "name": p["name"], "country": p["country"],
               "lat": p["lat"], "lon": p["lon"]}
        # Rolling 30-day value; normal = mean of the same calendar day over the norm years.
        for col, how, key in (("precip_mm", "sum", "rain"), ("temp_mean_c", "mean", "temp")):
            roll = d[col].rolling(WINDOW_DAYS, min_periods=WINDOW_DAYS - 2)
            value = roll.sum() if how == "sum" else roll.mean()
            frame = value.rename("v").to_frame()
            frame["day"] = frame.index.strftime("%m-%d")
            in_norm = (frame.index >= config.NORM_START) & (frame.index <= config.NORM_END)
            norm = frame[in_norm].groupby("day")["v"].mean()
            frame = frame.dropna(subset=["v"])
            # Compare the newest 30-day value with the normal of that day.
            last = frame.iloc[-1]
            n = float(norm.get(last["day"], np.nan))
            if key == "rain":
                out.update(rain_mm=float(last["v"]), rain_norm=n,
                           rain_pct=anomaly(float(last["v"]), n, "rain"))
            else:
                out.update(temp_c=float(last["v"]), temp_diff=float(last["v"]) - n)
            out["last_date"] = frame.index[-1].date()
        rows.append(out)
    return pd.DataFrame(rows)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def conditions_sentence(points: pd.DataFrame, roni: float | None, phase: str | None) -> str:
    """Sentence under the key figures, e.g. "2 of 3 locations got less rain than normal …"."""
    if points.empty:
        return ""
    # How many locations were drier than normal, and which one was driest.
    drier = int((points["rain_pct"] < 0).sum())
    driest = points.loc[points["rain_pct"].idxmin()]
    text = (f"{drier} of {len(points)} locations got less rain than normal in the last 30 days. "
            f"Driest: {driest['name']} with {driest['rain_mm']:,.0f} mm instead of "
            f"{driest['rain_norm']:,.0f} mm ({_signed(driest['rain_pct'], 0)} %).")
    # Optional El Niño value with its phase.
    if roni is not None:
        text += f" The El Niño index stands at {_signed(roni, 2)} ({phase})."
    return text


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def _signed(value: float, decimals: int) -> str:
    """+1.97 / −28 with a real minus sign."""
    return f"{value:+.{decimals}f}".replace("-", "−")


# ---------- Price and weather on one axis ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def period_sentence(prices: pd.DataFrame, monthly: pd.DataFrame, variable: str,
                    unit: str = "USD/t") -> str:
    """Computed sentence under chart 2: price change, most extreme months, count of dry months."""
    if prices.empty or monthly.empty:
        return ""
    # Price change over the period and the most extreme months.
    first, last = float(prices["close"].iloc[0]), float(prices["close"].iloc[-1])
    lo = monthly.loc[monthly["anomaly"].idxmin()]
    hi = monthly.loc[monthly["anomaly"].idxmax()]
    month = lambda r: r["month"].strftime("%B %Y")  # noqa: E731
    # Sentence for rain (in %) or temperature (in °C).
    if variable == "rain":
        extremes = (f"Driest month: {month(lo)} ({_signed(lo['anomaly'], 0)} %); "
                    f"wettest: {month(hi)} ({_signed(hi['anomaly'], 0)} %). "
                    f"{int((monthly['anomaly'] < 0).sum())} of {len(monthly)} months were drier "
                    "than normal.")
    else:
        extremes = (f"Warmest month: {month(hi)} ({_signed(hi['anomaly'], 1)} °C); "
                    f"coolest: {month(lo)} ({_signed(lo['anomaly'], 1)} °C). "
                    f"{int((monthly['anomaly'] > 0).sum())} of {len(monthly)} months were warmer "
                    "than normal.")
    return (f"In this period the price moved from {first:,.0f} to {last:,.0f} {unit} "
            f"({_signed((last / first - 1) * 100, 0)} %). {extremes}")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def enso_phases(enso: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp, str]]:
    """Runs of consecutive El Niño or La Niña months as (start, end, phase).

    Each month of the index stands for the three-month season centred on it; a
    run is drawn from the first day of its first month to the end of its last month.
    """
    runs: list[tuple[pd.Timestamp, pd.Timestamp, str]] = []
    # Walk through the months and join neighbouring months of the same phase.
    for _, row in enso.sort_values("month").iterrows():
        start = row["month"]
        end = start + pd.offsets.MonthEnd(0)
        if row["phase"] == "Neutral":
            continue
        if runs and runs[-1][2] == row["phase"] and runs[-1][1] + pd.Timedelta(days=1) == start:
            runs[-1] = (runs[-1][0], end, row["phase"])
        else:
            runs.append((start, end, row["phase"]))
    return runs


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def enso_sentence(enso: pd.DataFrame) -> str:
    """Latest value and the El Niño phases of the period."""
    if enso.empty:
        return ""
    # Latest value, number of El Niño phases and the strongest value.
    last = enso.iloc[-1]
    ninos = sum(1 for r in enso_phases(enso) if r[2] == "El Niño")
    top = enso.loc[enso["roni"].idxmax()]
    return (f"Latest value {_signed(last['roni'], 2)} ({last['phase']}, season {last['season']} "
            f"{last['month'].year}). In the selected period there were {ninos} El Niño phases; "
            f"the strongest value was {_signed(top['roni'], 2)} in {top['month']:%B %Y}.")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def season_sentence(daily: pd.Series, variable: str, band: pd.DataFrame, country: str) -> str:
    """Sentence under the season chart for the newest day."""
    if daily.dropna().empty or band.empty:
        return ""
    # Running value of this year on its last day against the normal band.
    last = daily.dropna().index[-1]
    profile = season_profile(daily, variable, last.year)
    if profile.empty:
        return ""
    day = int(profile.index[-1])
    value, mean = float(profile.iloc[-1]), float(band.loc[day, "mean"])
    low, high = float(band.loc[day, "low"]), float(band.loc[day, "high"])
    # Position against the band, then one sentence per variable.
    inside = "inside" if low <= value <= high else ("below" if value < low else "above")
    when = f"{last.day} {last:%b %Y}"
    if variable == "rain":
        return (f"By {when}, {country} received {value:,.0f} mm since 1 January, "
                f"{_signed((value / mean - 1) * 100, 0)} % against the average for this date and "
                f"{inside} the normal range ({low:,.0f} mm – {high:,.0f} mm).")
    return (f"On {when} the 7-day mean temperature in {country} was {value:.1f} °C, "
            f"{_signed(value - mean, 1)} °C against the average for this date and {inside} the "
            f"normal range ({low:.1f} – {high:.1f} °C).")


# ---------- Share of world production (fixed ICCO figures) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def share(season: str) -> dict:
    """Shares of Côte d'Ivoire, Ghana and the rest of the world in one season, from ICCO tonnes.

    Returns:
        Dict with civ, gha, rest, both (all in % of world production), tonnes_both
        and tonnes_world (in million tonnes).
    """
    t = facts.ICCO_PRODUCTION[season]
    world = t["WORLD"]
    return {"civ": t["CIV"] / world * 100, "gha": t["GHA"] / world * 100,
            "rest": (world - t["CIV"] - t["GHA"]) / world * 100,
            "both": (t["CIV"] + t["GHA"]) / world * 100,
            "tonnes_both": (t["CIV"] + t["GHA"]) / 1000, "tonnes_world": world / 1000}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def harvest_change(first: str = "2022/23", second: str = "2023/24") -> float:
    """Change of the CI + GH harvest between two seasons in % (ICCO tonnes)."""
    a, b = facts.ICCO_PRODUCTION[first], facts.ICCO_PRODUCTION[second]
    return ((b["CIV"] + b["GHA"]) / (a["CIV"] + a["GHA"]) - 1) * 100


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_supply_logic.py + test_consistency.py
def period_start(code: str, last_day: date) -> date:
    """Start of the Supply period; "ALL" means since 1 January 2000 (the price starts there)."""
    from cocoa_risk import state  # local import keeps this module free of Streamlit at import
    if code == "ALL":
        return date(2000, 1, 1)
    return state.period_range(code, last_day)[0]
