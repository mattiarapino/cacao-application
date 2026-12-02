"""Calculations of the Data page (views/data.py), without Streamlit.

Plain functions on pandas tables and catalog entries, so every status, count and
sentence on the page can be checked in tests/test_data_logic.py.

- Freshness of a series: up to date, waiting for the source, update failed.
- When the next value of a series is due.
- Update results grouped by provider and a one-sentence summary.
- The overview table with search and filters, pages per series, references per page.
- Export: check of the choice, period of the quick picks, CSV table.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

import pandas as pd

from cocoa_risk import catalog
from cocoa_risk.formatting import fmt_day, fmt_int, fmt_month

# Topics of the filter on the Data page; catalog categories are grouped into them.
TOPICS: dict[str, tuple[str, ...]] = {
    "Price": ("Price",), "Weather": ("Weather",), "Climate": ("Climate",), "FX": ("FX",),
    "Commodities": ("Commodity", "Fuel"), "Shares": ("Equity",), "Market": ("Market", "Logistics"),
}
STATUS_TEXT: dict[str, str] = {"ok": "Up to date", "wait": "Waiting for source",
                               "fail": "Update failed", "none": "Not loaded yet"}
# One period of tolerance per frequency (weekend and holidays for trading days).
_TOLERANCE_DAYS: dict[str, int] = {"B": 4, "D": 2, "W": 8}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def topic_of(category: str) -> str:
    """Topic of the Data page filter for a catalog category, e.g. "Equity" -> "Shares"."""
    return next((t for t, cats in TOPICS.items() if category in cats), category)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def _month_end(day: date) -> date:
    """Last day of the month of `day` (a monthly value is complete only then)."""
    return (pd.Timestamp(day) + pd.offsets.MonthEnd(0)).date()


# ---------- Freshness ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def freshness_status(freq: str, lag_days: int, last_date: date | None,
                     last_run_status: str | None, checked: date) -> str:
    """Status of one series: "ok", "wait" (source has not published yet), "fail" or "none".

    Up to date means the newest value is at most one period older than what the source
    could have published by the day of the last check (decision D5). The last check, not
    today, is the reference: without an update the app cannot know of newer values.

    Args:
        freq: "B", "D", "W" or "M" (catalog).
        lag_days: Days between the end of a period and its publication (catalog).
        last_date: Newest stored date (a monthly value is dated on the 1st of its month).
        last_run_status: Status of the newest update_log entry of the series, or None.
        checked: Day of that newest update run.
    """
    # A failed last update wins over everything else.
    if last_run_status in ("offline", "error"):
        return "fail"
    if last_date is None:
        return "none"
    # Newest value that should already be published, given the source's delay.
    published_until = checked - timedelta(days=lag_days)
    if freq == "M":
        ok = _month_end(last_date) >= (pd.Timestamp(published_until)
                                       - pd.DateOffset(months=1)).date()
    else:
        ok = last_date >= published_until - timedelta(days=_TOLERANCE_DAYS[freq])
    return "ok" if ok else "wait"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def _part_of_month(day: date) -> str:
    """"early" / "mid" / "late" for days 1–10 / 11–20 / 21–31."""
    return "early" if day.day <= 10 else "mid" if day.day <= 20 else "late"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def next_expected(freq: str, lag_days: int, last_date: date) -> str:
    """When the next value is due, e.g. "early Dec 2026" (monthly) or "25 Nov 2026" (daily).

    Monthly: the month after the newest one, published lag_days after its end.
    Daily and weekly: the next trading day, day or week after the newest, plus the lag.
    """
    if freq == "M":
        nxt = (pd.Timestamp(last_date) + pd.DateOffset(months=1)).date()
        due = _month_end(nxt) + timedelta(days=lag_days)
        return f"{_part_of_month(due)} {fmt_month(due)}"
    step = {"B": pd.offsets.BDay(1), "D": pd.DateOffset(days=1), "W": pd.DateOffset(weeks=1)}[freq]
    due = (pd.Timestamp(last_date) + step).date() + timedelta(days=lag_days)
    return fmt_day(due)


# ---------- Update results ----------
_RANK = {"ok": 0, "wait": 1, "none": 1, "fail": 2}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def group_results(results: list, overview: pd.DataFrame) -> list[dict]:
    """Update results of the 15 series as one row per provider (fixed order of the catalog).

    Args:
        results: update.UpdateResult per series (source = series ID, status, rows_added).
        overview: queries.data_overview() (rows and newest date per series), for the
            stored rows and the next due date.

    Returns:
        Per provider: provider, name, series, status ("ok"/"fail"), rows_added, text.
    """
    # Results and stored rows by series, for one line per provider.
    by_id = {r.source: r for r in results}
    info = overview.set_index("series_id") if not overview.empty else overview
    out = []
    for prov, name in catalog.PROVIDER_NAMES.items():
        series = [s for s in catalog.SERIES if s.provider == prov and s.series_id in by_id]
        if not series:
            continue
        # Status of this provider: failed, new rows, or nothing new yet.
        res = [by_id[s.series_id] for s in series]
        failed = [r for r in res if r.status != "ok"]
        added = sum(r.rows_added for r in res)
        stored = sum(int(info.loc[s.series_id, "rows"]) for s in series
                     if s.series_id in info.index)
        if failed:
            word = "No answer" if all(r.status == "offline" for r in failed) else "Error"
            text = f"{word}. The {fmt_int(stored)} stored rows stay in use."
        elif added:
            text = "Loaded."
        else:
            # Nothing new: say when the next value is due, if all series agree.
            dues = [next_expected(s.frequency, s.publication_lag_days, info.loc[s.series_id, "last"])
                    for s in series if s.series_id in info.index
                    and pd.notna(info.loc[s.series_id, "last"])]
            text = "No new value." + (f" Next one due {dues[0]}." if len(set(dues)) == 1 else "")
        out.append({"provider": prov, "name": name, "series": len(series),
                    "status": "fail" if failed else "ok", "rows_added": added, "text": text})
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def update_summary(groups: list[dict], overview: pd.DataFrame) -> str:
    """One sentence on an update run, e.g. "5 of 6 sources updated, 46 new rows. FRED did not
    answer. The app keeps working with the FRED data stored until 20 Nov 2026. Try again later."
    """
    if not groups:
        return "No update has run yet."
    # Count failed providers and new rows.
    failed = [g for g in groups if g["status"] == "fail"]
    added = sum(g["rows_added"] for g in groups)
    n = len(groups)
    if len(failed) == n:
        return ("No source could be updated. Is the internet connection on? The app keeps "
                "working with the stored data.")
    rows = f"{fmt_int(added)} new row{'s' if added != 1 else ''}"
    # All fine, or which providers failed and until when their data is stored.
    if not failed:
        return (f"All {n} sources checked, {rows}." if added else
                f"All {n} sources checked. Everything stored is already the newest data.")
    text = f"{n - len(failed)} of {n} sources updated, {rows}."
    for g in failed:
        ids = [s.series_id for s in catalog.SERIES if s.provider == g["provider"]]
        lasts = overview.loc[overview["series_id"].isin(ids), "last"].dropna()
        until = f" stored until {fmt_day(max(lasts))}" if len(lasts) else " stored so far"
        text += (f" {g['name']} did not answer. The app keeps working with the {g['name']} "
                 f"data{until}.")
    return text + " Try again later."


# ---------- Overview table ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def overview_table(overview: pd.DataFrame, search: str = "", provider: str | None = None,
                   topic: str | None = None) -> pd.DataFrame:
    """The table "All data sets": one format for all dates, filtered by search, provider, topic.

    Monthly series show their month ("Sep 2026"), all others the day ("24 Nov 2026").

    Returns:
        DataFrame series_id, Data set, Topic, Source, Every, From, Newest, Rows, Status.
    """
    cols = ["series_id", "Data set", "Topic", "Source", "Every", "From", "Newest", "Rows",
            "Status"]
    if overview.empty:
        return pd.DataFrame(columns=cols)
    # Add readable topic and provider names, then apply the filters.
    o = overview.copy()
    o["topic"] = o["category"].map(topic_of)
    o["provider_name"] = o["source"].map(catalog.PROVIDER_NAMES)
    if provider:
        o = o[o["source"] == provider]
    if topic and topic != "All":
        o = o[o["topic"] == topic]
    # Free-text search: every word must appear somewhere in the row.
    if search.strip():
        words = search.strip().lower().split()
        hay = (o["name"] + " " + o["series_id"] + " " + o["topic"] + " " + o["provider_name"]
               + " " + o["unit"]).str.lower()
        o = o[hay.apply(lambda h: all(w in h for w in words))]

    def fmt(d, code):
        """Monthly series show the month, all others the exact day."""
        if d is None or pd.isna(d):
            return "–"
        return fmt_month(d) if code == "M" else fmt_day(d)

    # Columns in the order shown on the Data page.
    return pd.DataFrame({
        "series_id": o["series_id"], "Data set": o["name"], "Topic": o["topic"],
        "Source": o["provider_name"], "Every": o["frequency"],
        "From": [fmt(d, c) for d, c in zip(o["first"], o["freq_code"])],
        "Newest": [fmt(d, c) for d, c in zip(o["last"], o["freq_code"])],
        "Rows": o["rows"], "Status": o["status_text"] if "status_text" in o else "",
    }, columns=cols).reset_index(drop=True)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def page_usage(series_pages: dict[str, tuple[str, ...]], pages: list[str]) -> dict[str, int]:
    """Number of series each page reads, for the given pages only (in their order)."""
    return {p: sum(p in used for used in series_pages.values()) for p in pages}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def publication_text(freq: str, lag_days: int) -> str:
    """When a value is published, e.g. "same day", "about 35 days after the month"."""
    if lag_days == 0:
        return "same day"
    period = {"M": "month", "W": "week"}.get(freq, "day")
    return f"about {lag_days} days after the {period}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def gap_text(freq: str, gap_days: int | None) -> str:
    """Longest gap between two stored values in plain words."""
    if gap_days is None:
        return "–"
    # Gaps up to one period length are normal for this frequency.
    if freq == "M":
        return "none, no month missing" if gap_days <= 31 else f"{gap_days} days"
    if freq == "W":
        return "none, no week missing" if gap_days <= 7 else f"{gap_days} days"
    if gap_days <= 1:
        return "none, no day missing"
    extra = " (weekends and holidays)" if freq == "B" else ""
    return f"{gap_days} days between two values{extra}"


# ---------- References ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def reference_usage(keys: list[str], texts: dict[str, str]) -> dict[str, list[str]]:
    """Pages on which each reference key is cited.

    Args:
        keys: Reference keys (references.py).
        texts: Page title -> source code of its view and content module.

    Returns:
        Key -> page titles that contain the key in quotes, in the order of texts.
    """
    return {k: [page for page, text in texts.items()
                if re.search(rf"[\"']{re.escape(k)}[\"']", text)] for k in keys}


# ---------- Export ----------
EXPORT_PERIODS: dict[str, int | None] = {"1Y": 1, "5Y": 5, "10Y": 10, "All": None}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def export_period(code: str, last: date, first: date) -> tuple[date, date]:
    """From and To of a quick pick: "5Y" with newest 24 Nov 2026 -> 24 Nov 2021 to 24 Nov 2026."""
    years = EXPORT_PERIODS[code]
    start = first if years is None else (pd.Timestamp(last) - pd.DateOffset(years=years)).date()
    return max(start, first), last


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def validate_export(ids: list[str], start: date | None, end: date | None) -> str | None:
    """Problem with an export choice in plain English, or None if the file can be made."""
    if not ids:
        return "Pick at least one data set."
    if start is None or end is None:
        return "Enter both dates."
    if end < start:
        return "\"To\" must be on or after \"From\"."
    return None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def export_table(wide: pd.DataFrame, labels: dict[str, str]) -> pd.DataFrame:
    """CSV-ready table: Date as YYYY-MM-DD, one column "Name [unit]" per series."""
    out = wide.rename(columns={"date": "Date", **labels})
    out["Date"] = pd.to_datetime(out["Date"]).dt.strftime("%Y-%m-%d")
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_data_logic.py
def lag_phrase(series_ids: list[str]) -> str:
    """Longest publication delay of some series in words, from the catalog (Limits text):
    7 days -> "about one week", 35 days -> "about one month"."""
    # The slowest source of the group decides the phrase.
    days = max(catalog.SERIES_BY_ID[i].publication_lag_days for i in series_ids)
    if days == 0:
        return "no delay"
    if days < 5:
        return f"about {days} days"
    if days <= 10:
        return "about one week"
    months = round(days / 30)
    return "about one month" if months <= 1 else f"about {months} months"
