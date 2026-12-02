"""Data page (R2-S4, R2-S5, R2-S7, R2-S3, R4-S6, R1-S2, R1-S3), after mockup Data V5.

Where every number comes from: pipeline sources -> database -> pages, the update
with its result per source, how far back each data set goes, the table of all data
sets with details, three quality checks, the CSV export, the limits of the tool
and the full APA 7 reference list. Calculations are in cocoa_risk/data_logic.py,
texts in cocoa_risk/content_data.py; all data comes from cocoa_risk/queries.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timezone
from html import escape
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_risk import (catalog, charts, config, data_logic as dl, facts, price_logic,
                        queries, references, ui, update, update_ui)
from cocoa_risk import content_data as txt
from cocoa_risk.formatting import fmt_day, fmt_int, fmt_month

P = config.PALETTE
C = config.CHART_COLORS
PROVIDER_KEY = "crt_data_provider"
TOPIC_KEY = "crt_data_topic"
SEARCH_KEY = "crt_data_search"
OPEN_KEY = "crt_data_open"            # series whose details are shown
TABLE_KEY = "crt_data_table"
COVER_KEY = "crt-data-chart-coverage"
SEEN_CLICK_KEY = "crt_data_cover_seen"  # last bar click that was applied
EX_SERIES_KEY = "crt_data_export_series"
EX_PERIOD_KEY = "crt_data_export_period"
EX_FROM_KEY = "crt_data_export_from"
EX_TO_KEY = "crt_data_export_to"
REF_KEY = "crt_data_ref_type"
# Pages that read data, in the order of the base plan (Data itself lists everything).
PIPE_PAGES: list[tuple[str, str]] = [
    ("home", "Home"), ("price", "Price"), ("supply", "Supply & climate"),
    ("compare", "Compare"), ("model", "Risk forecast"), ("procurement", "Procurement"),
]
SQUARE = {"ok": "crt-sq crt-sq--ok", "wait": "crt-sq crt-sq--wait", "fail": "crt-sq crt-sq--fail",
          "none": "crt-sq crt-sq--wait"}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _local(ts: datetime) -> datetime:
    """UTC time stamp from the update log in Swiss time (config.LOCAL_TZ)."""
    return ts.astimezone(ZoneInfo(config.LOCAL_TZ))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _when(ts: datetime | None) -> str:
    """"24 Nov 2026, 22:29" in Swiss time."""
    if ts is None:
        return "–"
    t = _local(ts)
    return f"{fmt_day(t.date())}, {t:%H:%M}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _md_italics(text: str) -> str:
    """APA entries mark titles with *...*; as HTML they become <i>...</i>."""
    return re.sub(r"\*(.+?)\*", r"<i>\1</i>", escape(text))


# ---------- Data (cached in queries) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _overview() -> pd.DataFrame:
    """data_overview plus the freshness status of each series."""
    # Catalog overview from the database; empty database: nothing to add.
    o = queries.data_overview().copy()
    if o.empty:
        return o
    # Status per series: newest value against the publication delay and the last run.
    log = queries.last_update_run()["rows"].set_index("source")
    status = []
    for _, r in o.iterrows():
        entry = log.loc[r["series_id"]] if r["series_id"] in log.index else None
        checked = (datetime.fromisoformat(entry["run_at"]).date() if entry is not None
                   else date.today())
        status.append(dl.freshness_status(r["freq_code"], r["publication_lag_days"], r["last"],
                                          entry["status"] if entry is not None else None,
                                          checked))
    o["state"] = status
    o["status_text"] = o["state"].map(dl.STATUS_TEXT)
    return o


# ---------- 1. Head ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_head() -> None:
    """Kicker, title and one sentence (R1)."""
    ui.page_head(txt.KICKER, txt.TITLE, txt.INTRO)


# ---------- 2. Pipeline ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _pipeline_html(summary: dict, overview: pd.DataFrame, selected: str | None) -> str:
    """Sources -> database -> pages as HTML with SVG lines (no JavaScript)."""
    # Providers on the left, pages on the right; pages not built yet are drawn faded.
    provs = list(catalog.PROVIDER_NAMES)
    usage = dl.page_usage(catalog.SERIES_PAGES, [p for p, _ in PIPE_PAGES])
    built = {item.get("url_path", "home") for item in config.NAV_ITEMS}
    # The SVG is 100 units wide and stretched to the box, so x values are percent:
    # source column ends at 32, database tile sits between 41 and 59, pages start at 68.
    height = 6 * 52
    ys_left = [height * (i + 0.5) / len(provs) for i in range(len(provs))]
    ys_right = [height * (i + 0.5) / len(PIPE_PAGES) for i in range(len(PIPE_PAGES))]
    mid = height / 2
    # Curved lines from every provider into the database and from it to every page.
    paths = []
    for p, y in zip(provs, ys_left):
        cls = "crt-pipe__line crt-pipe__line--on" if p == selected else "crt-pipe__line"
        paths.append(f'<path class="{cls}" d="M32 {y:.0f} C37 {y:.0f} 36 {mid:.0f} 41 {mid:.0f}"/>')
    for (p, _), y in zip(PIPE_PAGES, ys_right):
        cls = "crt-pipe__line" + (" crt-pipe__line--off" if p not in built else "")
        paths.append(f'<path class="{cls}" d="M59 {mid:.0f} C64 {mid:.0f} 63 {y:.0f} 68 {y:.0f}"/>')
    # SVG lines, provider and page labels, database tile in the middle.
    svg = (f'<svg class="crt-pipe__svg" viewBox="0 0 100 {height}" preserveAspectRatio="none" '
           f'aria-hidden="true">{"".join(paths)}</svg>')
    left = "".join(
        f'<div class="crt-pipe__node{" crt-pipe__node--on" if p == selected else ""}" '
        f'style="top:{y - 22:.0f}px"><b>{escape(catalog.PROVIDER_NAMES[p])}</b>'
        f'<span>{escape(catalog.PROVIDER_ACCESS[p])} · '
        f'{escape(txt.PIPE_SERIES.format(n=len(catalog.by_provider(p))))}</span></div>'
        for p, y in zip(provs, ys_left))
    right = "".join(
        f'<div class="crt-pipe__node{" crt-pipe__node--off" if p not in built else ""}" '
        f'style="top:{y - 22:.0f}px"><b>{escape(name)}</b><span>'
        f'{escape(txt.PIPE_READS.format(n=usage[p]) if p in built and usage[p] else txt.PIPE_SOON)}'
        f'</span></div>' for (p, name), y in zip(PIPE_PAGES, ys_right))
    first = fmt_month(summary["first"]) if summary["first"] else "–"
    last = fmt_day(summary["last"]) if summary["last"] else "–"
    db_tile = (f'<div class="crt-pipe__db" style="top:{mid - 70:.0f}px"><span>{txt.PIPE_DB}</span>'
               f'<b>{fmt_int(summary["rows"])}</b><span>rows in {summary["series"]} series</span>'
               f'<span>{first} to {last}</span><span>SQLite, {summary["size_mb"]:.1f} MB</span>'
               f'</div>')
    heads = (f'<div class="crt-pipe__heads"><span>{txt.PIPE_SOURCES}</span><span></span>'
             f'<span>{txt.PIPE_PAGES}</span></div>')
    return (f'{heads}<div class="crt-pipe" style="height:{height}px">{svg}'
            f'<div class="crt-pipe__col crt-pipe__col--l">{left}</div>{db_tile}'
            f'<div class="crt-pipe__col crt-pipe__col--r">{right}</div></div>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _provider_changed() -> None:
    """Provider and topic filter exclude each other: picking a provider resets the topic."""
    if st.session_state.get(PROVIDER_KEY):
        st.session_state[TOPIC_KEY] = "All"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _topic_changed() -> None:
    """Picking a topic clears the provider filter (see _provider_changed)."""
    if st.session_state.get(TOPIC_KEY) not in (None, "All"):
        st.session_state[PROVIDER_KEY] = None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_pipeline(overview: pd.DataFrame) -> None:
    """Section 2: sources -> database -> pages, status of the last update, provider filter (R2-S4)."""
    with ui.section(txt.PIPE_TITLE, txt.PIPE_TEXT, "data-pipe"):
        # Pipeline drawing, then one sentence on the last update run.
        summary = queries.db_summary()
        selected = st.session_state.get(PROVIDER_KEY)
        st.html(_pipeline_html(summary, overview, selected))
        log = queries.last_update_run()
        if log["rows"].empty:
            status = txt.PIPE_NEVER
        else:
            last_run = max(datetime.fromisoformat(t) for t in log["rows"]["run_at"])
            bad = int((log["rows"]["status"] != "ok").sum())
            n = len(catalog.SERIES)
            status = (txt.PIPE_OK.format(n=n, when=_when(last_run)) if not bad
                      else txt.PIPE_BAD.format(bad=bad, n=n, when=_when(last_run)))
        st.html(f'<p class="crt-explain">{escape(status)} {escape(txt.PIPE_RULE)}</p>')
        # Provider filter; it also filters the coverage chart and the table below.
        st.pills(txt.PIPE_FILTER, list(catalog.PROVIDER_NAMES), key=PROVIDER_KEY,
                 format_func=catalog.PROVIDER_NAMES.get, on_change=_provider_changed)


# ---------- 3. Update ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _results_from_log() -> list[update.UpdateResult]:
    """Rebuild the last run's results from the update_log table (after a restart or reload)."""
    rows = queries.last_update_run()["rows"]
    names = {s.series_id: s.name for s in catalog.SERIES}
    return [update.UpdateResult(r["source"], names.get(r["source"], r["source"]), r["status"],
                                int(r["rows_added"]), r["message"] or "")
            for _, r in rows.iterrows() if r["source"] in names]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_update(overview: pd.DataFrame) -> None:
    """Section 3: update button and the result per source, grouped by provider (R2-S5).

    Shows the results of this session if there are any, otherwise those of the last run
    in the log, so the table is never empty after a fresh start.
    """
    with ui.section(txt.UP_TITLE, txt.UP_TEXT, "data-update"):
        # Update button with the time of the last update next to it.
        last = queries.freshness()["last_update"]
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            clicked = st.button(txt.UP_BUTTON, key="crt-data-update", type="primary",
                                icon=":material/refresh:")
            st.html(f'<p class="crt-source">{escape(txt.UP_LAST.format(when=_when(last)))}</p>',
                    width="content")
        if clicked:
            update_ui.run_update()
            st.rerun()  # pipeline, table and header show the new state
        # Results of this session, otherwise of the last logged run.
        results = st.session_state.get(update_ui.RESULTS_KEY)
        if not results:
            results = _results_from_log()
            if results:
                st.html(f'<p class="crt-source">{escape(txt.UP_FROM_LOG.format(when=_when(last)))}</p>')
        if not results:
            ui.empty_state(txt.NO_DATA)
            return
        # One row per provider, a summary sentence and the full log in an expander.
        groups = dl.group_results(results, overview)
        head = "".join(f"<th>{escape(h)}</th>" for h in txt.UP_COLUMNS)
        body = "".join(
            f'<tr><td><span class="{SQUARE[g["status"]]}"></span>{escape(g["name"])}</td>'
            f'<td>{g["series"]}</td><td>{escape(g["text"])}</td>'
            f'<td class="crt-table__num">{fmt_int(g["rows_added"])}</td></tr>' for g in groups)
        st.html(f'<table class="crt-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody>'
                '</table>')
        st.html(f'<p class="crt-explain">{escape(dl.update_summary(groups, overview))}</p>')
        with st.expander(txt.UP_DETAILS):
            st.dataframe(update_ui.results_table(results), hide_index=True, width="stretch")


# ---------- 4. Coverage ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _coverage_figure(o: pd.DataFrame, open_id: str | None) -> go.Figure:
    """Gantt-like bars from the first to the last value of each series, coloured by freshness."""
    o = o.dropna(subset=["first", "last"]).iloc[::-1]
    fill = {"ok": C["second"], "wait": C["minor"], "fail": P["white"], "none": C["minor"]}
    start = pd.to_datetime(o["first"])
    end = pd.to_datetime(o["last"]) + pd.Timedelta(days=1)  # last day counts in full
    # On a date axis Plotly reads bar lengths as milliseconds from the base.
    fig = go.Figure(go.Bar(
        y=o["name"], base=start, x=(end - start).dt.total_seconds() * 1000, orientation="h",
        customdata=o["series_id"],
        marker={"color": [fill[s] for s in o["state"]],
                "line": {"color": [P["vinho"] if s == "fail" or i == open_id else P["white"]
                                   for s, i in zip(o["state"], o["series_id"])],
                         "width": [2 if s == "fail" or i == open_id else 0
                                   for s, i in zip(o["state"], o["series_id"])]}},
        hovertext=[f"{n}<br>{fmt_day(f)} to {fmt_day(l)}<br>{fmt_int(r)} values, {fq}<br>"
                   f"{catalog.PROVIDER_NAMES[p]}" for n, f, l, r, fq, p in
                   zip(o["name"], o["first"], o["last"], o["rows"], o["frequency"], o["source"])],
        hoverinfo="text", width=0.62))
    charts.base_layout(fig, height=26 * len(o) + 50, hovermode="closest")
    fig.update_xaxes(type="date", range=["1949-06-01", f"{date.today().year + 1}-06-01"],
                     dtick="M120", tickformat="%Y", showgrid=True)
    fig.update_yaxes(showgrid=False, fixedrange=True, automargin=True)
    fig.update_layout(margin=dict(charts.MARGIN, l=10, t=8), dragmode=False, bargap=0.3)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_coverage(o: pd.DataFrame) -> None:
    """Section 4: how far back each data set goes; a click on a bar opens its details."""
    with ui.section(txt.COV_TITLE, txt.COV_TEXT, "data-cover"):
        # Topic filter (the provider filter from above wins if set).
        topics = ["All", *dl.TOPICS]
        st.session_state.setdefault(TOPIC_KEY, "All")
        topic = st.pills(txt.COV_TOPIC, topics, key=TOPIC_KEY, on_change=_topic_changed) or "All"
        provider = st.session_state.get(PROVIDER_KEY)
        shown = o.copy()
        shown["topic"] = shown["category"].map(dl.topic_of)
        if provider:
            shown = shown[shown["source"] == provider]
        elif topic != "All":
            shown = shown[shown["topic"] == topic]
        if shown.empty:
            ui.empty_state(txt.TAB_NONE)
            return
        # Coverage chart; a click on a bar opens the detail of that series below.
        event = st.plotly_chart(_coverage_figure(shown, st.session_state.get(OPEN_KEY)),
                                width="stretch", key=COVER_KEY, config=charts.CHART_CONFIG,
                                theme=None, on_select="rerun", selection_mode="points")
        points = event.selection.points if event else []
        picked = points[0].get("customdata") if points else None
        if picked and picked != st.session_state.get(SEEN_CLICK_KEY):
            st.session_state[SEEN_CLICK_KEY] = picked
            st.session_state[OPEN_KEY] = picked
            st.session_state.pop(TABLE_KEY, None)  # the click wins over an old table row
            st.rerun()
        # Legend of the status colours and the source line.
        legend = " ".join(f'<span><span class="{SQUARE[k]}"></span>{escape(t)}</span>'
                          for k, t in txt.COV_LEGEND)
        st.html(f'<p class="crt-legendrow">{legend}</p>')
        st.html(f'<p class="crt-source">{escape(txt.COV_SOURCE)}</p>')


# ---------- 5. Table and details ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _mini_figure(s: pd.Series, unit: str) -> go.Figure:
    """Small sparkline of the last values, with the latest value written at the end."""
    # Last years as a line, the newest value as a labelled point.
    fig = go.Figure(go.Scatter(x=s.index, y=s.values, mode="lines",
                               line={"color": C["main"], "width": 1.5},
                               hovertemplate=f"%{{x|%b %Y}} · %{{y:,.2f}} {unit}<extra></extra>"))
    fig.add_trace(go.Scatter(x=[s.index[-1]], y=[s.values[-1]], mode="markers+text",
                             text=[f"{s.values[-1]:,.2f}".rstrip("0").rstrip(".")],
                             textposition="middle left", marker={"color": C["main"], "size": 6},
                             hoverinfo="skip"))
    # Small chart without axes.
    charts.base_layout(fig, height=110, hovermode="closest")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(margin={"l": 4, "r": 4, "t": 6, "b": 6}, showlegend=False)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _detail(o: pd.DataFrame, series_id: str) -> None:
    """Detail box of one series: reason, unit, publication lag, gaps, pages and a mini chart."""
    # Catalog entry and the pages that use this series.
    row = o[o["series_id"] == series_id]
    if row.empty:
        return
    r = row.iloc[0]
    s = catalog.SERIES_BY_ID[series_id]
    built = {item.get("url_path", "home"): item["title"] for item in config.NAV_ITEMS}
    used = ", ".join(built[p] for p in r["pages"] if p in built) or "–"
    # Detail box: title, facts table, small chart and a link to the source.
    with st.container(key="crt-data-detail"):
        st.html(f'<p class="crt-detail__title">{escape(s.name)} · {escape(dl.STATUS_TEXT[r["state"]])}</p>'
                '<dl class="crt-detail">'
                f'<dt>{txt.DET_REASON}</dt><dd>{escape(s.reason)}</dd>'
                f'<dt>{txt.DET_UNIT}</dt><dd>{escape(s.unit)}</dd>'
                f'<dt>{txt.DET_PUB}</dt><dd>{escape(dl.publication_text(s.frequency, s.publication_lag_days))}</dd>'
                f'<dt>{txt.DET_GAP}</dt><dd>{escape(dl.gap_text(s.frequency, r["longest_gap_days"]))}</dd>'
                f'<dt>{txt.DET_USED}</dt><dd>{escape(used)}</dd></dl>')
        recent = queries.series_recent(series_id)
        if len(recent) > 1:
            unit = "mm per month" if series_id == "weather" else s.unit
            charts.show(_mini_figure(recent, unit), "crt-data-chart-mini")
            st.html(f'<p class="crt-source">{escape(txt.DET_MINI)}</p>')
        st.link_button(txt.DET_LINK, s.source_url, icon=":material/open_in_new:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_overview(o: pd.DataFrame) -> None:
    """Section 5: searchable table of all data sets; selecting a row opens its details (R2-S7)."""
    with ui.section(txt.TAB_TITLE, txt.TAB_TEXT, "data-table"):
        # Search field; provider and topic filters come from the sections above.
        search = st.text_input(txt.TAB_SEARCH, key=SEARCH_KEY, placeholder=txt.TAB_SEARCH_PH,
                               width=320)
        provider = st.session_state.get(PROVIDER_KEY)
        topic = st.session_state.get(TOPIC_KEY) or "All"
        table = dl.overview_table(o, search, provider, None if provider else topic)
        st.html(f'<p class="crt-source">{escape(txt.TAB_COUNT.format(shown=len(table), total=len(o), rows=fmt_int(table["Rows"].sum())))}</p>')
        if table.empty:
            ui.empty_state(txt.TAB_NONE)
        else:
            # Table with one selectable row; a selected row opens its detail.
            event = st.dataframe(
                table.drop(columns="series_id"), hide_index=True, width="stretch", key=TABLE_KEY,
                height=35 * (len(table) + 1) + 3,  # all rows visible, no inner scrolling
                on_select="rerun", selection_mode="single-row",
                column_config={"Rows": st.column_config.NumberColumn(format="%,d"),
                               "Data set": st.column_config.TextColumn(width="large")})
            rows = event.selection.rows if event else []
            if rows and rows[0] < len(table):
                st.session_state[OPEN_KEY] = table["series_id"].iloc[rows[0]]
        open_id = st.session_state.get(OPEN_KEY)
        if open_id:
            _detail(o, open_id)
        else:
            st.html(f'<p class="crt-source">{escape(txt.DET_HINT)}</p>')


# ---------- 6. Quality ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _xcheck_figure(xc: pd.DataFrame) -> go.Figure:
    """Monthly gap between CC=F and the IMF price in %; gaps above 10 % are highlighted."""
    # Monthly difference to the IMF price; bars beyond ±10 % are dark.
    big = xc["diff_pct"].abs() > 10
    fig = go.Figure(go.Bar(x=xc["month"], y=xc["diff_pct"],
                           marker={"color": [C["main"] if b else C["minor"] for b in big]},
                           hovertemplate="%{x|%b %Y}: %{y:+.1f} %<extra></extra>"))
    charts.base_layout(fig, height=130, hovermode="closest", y_format="+.0f")
    fig.update_xaxes(visible=False)
    fig.update_yaxes(ticksuffix=" %", nticks=3, fixedrange=True)
    fig.update_layout(margin={"l": 40, "r": 4, "t": 6, "b": 6}, bargap=0.15)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _points_figure(points: pd.DataFrame) -> go.Figure:
    """The weather points as a tiny lon/lat scatter, split by country."""
    fig = go.Figure()
    for country, color in (("CIV", C["main"]), ("GHA", C["second"])):
        p = points[points["country"] == country]
        fig.add_trace(go.Scatter(x=p["lon"], y=p["lat"], mode="markers",
                                 marker={"symbol": "square", "size": 10, "color": color},
                                 hovertext=p["name"], hoverinfo="text", name=country))
    # Dashed line at about 3.1° W: the border between Côte d'Ivoire and Ghana.
    fig.add_vline(x=-3.1, line={"color": C["minor"], "dash": "dash", "width": 1})
    charts.base_layout(fig, height=130, hovermode="closest")
    fig.update_xaxes(visible=False, range=[-8, 0], fixedrange=True)
    fig.update_yaxes(visible=False, range=[4.3, 7.4], fixedrange=True)
    fig.update_layout(margin={"l": 4, "r": 4, "t": 6, "b": 6}, showlegend=False)
    fig.add_annotation(x=-6.4, y=7.3, text="Côte d'Ivoire", showarrow=False,
                       font={"size": 11, "color": P["vinho"]})
    fig.add_annotation(x=-1.5, y=7.3, text="Ghana", showarrow=False,
                       font={"size": 11, "color": P["verde"]})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_quality(o: pd.DataFrame) -> None:
    """Section 6: three quality checks: price cross-check, weather points, last update log (R2-S3)."""
    with ui.section(txt.Q_TITLE, txt.Q_TEXT, "data-quality", boxed=False):
        # Three boxes: cross-check with the IMF, weather locations, update log.
        cols = st.columns(3, gap="small")
        with cols[0], st.container(key="crt-box-data-q1", height="stretch"):
            st.html(f'<p class="crt-settings__title">{txt.Q_XCHECK}</p>')
            xc = queries.price_vs_imf()
            since = xc[xc["month"].dt.year >= 2015] if not xc.empty else xc
            stats = price_logic.crosscheck_stats(xc, since)
            if stats is None or stats["mean_abs"] is None:
                ui.empty_state(txt.NO_DATA)
            else:
                st.html(f'<p class="crt-q__big">{stats["mean_abs"]:.1f} %</p>')
                charts.show(_xcheck_figure(since), "crt-data-chart-xcheck")
                st.html(f'<p class="crt-source">{escape(txt.Q_XCHECK_TEXT.format(n=stats["months_since"], month=fmt_month(stats["largest_month"]), value=f"{stats["largest"]:+.1f} %"))}</p>')
                st.page_link("views/price.py", label=txt.Q_XCHECK_LINK,
                             icon=":material/arrow_forward:")
        with cols[1], st.container(key="crt-box-data-q2", height="stretch"):
            st.html(f'<p class="crt-settings__title">{txt.Q_WEATHER}</p>')
            points = queries.weather_points()
            w = o[o["series_id"] == "weather"]
            st.html(f'<p class="crt-q__big">{len(points)}</p>')
            charts.show(_points_figure(points), "crt-data-chart-points")
            first = w["first"].iloc[0] if not w.empty and pd.notna(w["first"].iloc[0]) else None
            st.html(f'<p class="crt-source">{escape(txt.Q_WEATHER_TEXT.format(first=fmt_day(first) if first else "–"))}</p>')
        with cols[2], st.container(key="crt-box-data-q3", height="stretch"):
            st.html(f'<p class="crt-settings__title">{txt.Q_LOG}</p>')
            log = queries.last_update_run()
            rows = log["rows"].set_index("source") if not log["rows"].empty else None
            # ok = in the log without error, fail = in the log with an error, wait = not run yet.
            states = [("ok" if rows is not None and s.series_id in rows.index
                       and rows.loc[s.series_id, "status"] == "ok" else
                       "fail" if rows is not None and s.series_id in rows.index else "wait")
                      for s in catalog.SERIES]
            good = states.count("ok")
            st.html(f'<p class="crt-q__big">{good} of {len(states)}</p>')
            grid = "".join(f'<span class="{SQUARE[k]}" title="{escape(s.name)}"></span>'
                           for k, s in zip(states, catalog.SERIES))
            st.html(f'<p class="crt-q__grid">{grid}</p>')
            errors = ("all without an error" if log["errors"] == 0 else
                      f"{log['errors']} with an error")
            st.html(f'<p class="crt-source">{escape(txt.Q_LOG_TEXT.format(checks=fmt_int(log["checks"]), errors=errors))}</p>')


# ---------- 7. Export ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _export_choices() -> dict[str, str]:
    """Series offered for the CSV export: IMF cocoa plus the series of the Compare page."""
    return {"imf_cocoa": catalog.SERIES_BY_ID["imf_cocoa"].name, **queries.compare_choices()}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _period_changed(first: date, last: date) -> None:
    """A quick pick (e.g. 5Y) fills both date fields."""
    code = st.session_state.get(EX_PERIOD_KEY)
    if code:
        st.session_state[EX_FROM_KEY], st.session_state[EX_TO_KEY] = \
            dl.export_period(code, last, first)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _dates_changed() -> None:
    """A date typed by hand replaces the quick pick."""
    st.session_state[EX_PERIOD_KEY] = None  # an own date replaces the quick pick


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_export() -> None:
    """Section 7: pick series and period, preview and download them as one CSV (R4-S6).

    Runs as a fragment, so changing the choice does not rerun the whole page.
    """
    try:
        # Export section; no data means nothing to export.
        with ui.section(txt.EX_TITLE, txt.EX_TEXT, "data-export"):
            summary = queries.db_summary()
            if summary["last"] is None:
                ui.empty_state(txt.NO_DATA)
                return
            # Choice of series and period (presets or own dates).
            first, last = date(1950, 1, 1), summary["last"]  # 1950 = oldest data (RONI)
            choices = _export_choices()
            st.session_state.setdefault(EX_SERIES_KEY, txt.EX_DEFAULT)
            st.session_state.setdefault(EX_PERIOD_KEY, "5Y")
            if EX_FROM_KEY not in st.session_state:
                _period_changed(first, last)
            picked = st.pills(txt.EX_SERIES, list(choices), selection_mode="multi",
                              format_func=choices.get, key=EX_SERIES_KEY)
            with st.container(horizontal=True, gap="medium", vertical_alignment="bottom"):
                st.segmented_control(txt.EX_PERIOD, list(dl.EXPORT_PERIODS), key=EX_PERIOD_KEY,
                                     on_change=_period_changed, args=(first, last))
                start = st.date_input(txt.EX_FROM, key=EX_FROM_KEY, format="DD.MM.YYYY",
                                      min_value=first, max_value=last, width=150,
                                      on_change=_dates_changed)
                end = st.date_input(txt.EX_TO, key=EX_TO_KEY, format="DD.MM.YYYY",
                                    min_value=first, max_value=last, width=150,
                                    on_change=_dates_changed)
            # Check the choice; show a short message if something is missing.
            problem = dl.validate_export(picked, start, end)
            if problem:
                st.error(problem, icon=":material/error:") if picked else st.info(problem)
                return
            # Wide table of the chosen series, preview and CSV download.
            wide = queries.series(tuple(picked), start, end, "absolute")
            table = dl.export_table(wide, {i: queries.series_label(i) for i in picked})
            if table.empty:
                ui.empty_state(txt.EX_EMPTY)
                return
            data = table.to_csv(index=False).encode("utf-8")
            st.dataframe(table.head(3), hide_index=True, width="stretch")
            st.html(f'<p class="crt-source">{escape(txt.EX_PREVIEW.format(rows=fmt_int(len(table)), cols=table.shape[1], kb=fmt_int(max(1, len(data) / 1000))))}</p>')
            st.download_button(txt.EX_BUTTON, data=data, file_name=f"cocoa_data_{start}_{end}.csv",
                               mime="text/csv", icon=":material/download:",
                               key="crt-export-download", on_click="ignore")
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# ---------- 8. Limits ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_limits() -> None:
    """Section 8: what the tool cannot do (R1-S2); publication lags come from the catalog."""
    ui.anchor("limits")
    with ui.section(txt.LIM_TITLE, txt.LIM_TEXT, "data-limits", boxed=False):
        fill = {"fx": dl.lag_phrase(["fx_chf_per_usd", "brent"]), "roni": dl.lag_phrase(["roni"]),
                "imf": dl.lag_phrase(["imf_cocoa"])}
        items = "".join(f"<li><b>{escape(t)}</b><span>{escape(x.format(**fill))}</span></li>"
                        for t, x in txt.LIMITS)
        st.html(f'<ul class="crt-limits">{items}</ul>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _jump_to_limits() -> None:
    """The footer link "Limits & sources" opens this page with ?jump=limits (decision D7)."""
    if st.query_params.get("jump") != "limits":
        return
    del st.query_params["jump"]
    st.html("<script>(function go(n){const e=document.getElementById('limits');"
            "if(e){e.scrollIntoView({block:'start'});}else if(n>0){setTimeout(()=>go(n-1),150);}"
            "})(40);</script>", unsafe_allow_javascript=True)


# ---------- 9. References ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _page_sources() -> dict[str, str]:
    """Source code of each page (view + its content module), to find the cited keys."""
    out = {}
    for item in config.NAV_ITEMS:
        name = item["file"].split("/")[-1].removesuffix(".py")
        files = [config.BASE_DIR / item["file"]]
        files += [config.BASE_DIR / "cocoa_risk" / f for f in
                  ("content.py" if name == "home" else f"content_{name}.py",)]
        text = " ".join(f.read_text(encoding="utf-8") for f in files if f.exists())
        # Facts (facts.py) carry their source key: add it for every fact the page uses.
        for name in set(re.findall(r"facts\.([A-Z][A-Z0-9_]+)", text)):
            source = getattr(getattr(facts, name, None), "source", None)
            text += f' "{source}"' if source else ""
        out[item["title"]] = text
    return out


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _used_on(key: str, usage: dict[str, list[str]]) -> str:
    """Pages that cite a reference; tools like Streamlit get a fixed label instead."""
    special = {"streamlit": txt.USED_WHOLE_APP, "claude": txt.USED_CODE, "yfinance": "Data (update)"}
    if key in special:
        return special[key]
    pages = [p for p in usage.get(key, []) if p != "Data"]
    return ", ".join(pages) or "Data"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_references() -> None:
    """Section 9: full APA 7 reference list with filter, copy box and the weather points (R1-S3)."""
    ui.anchor("references")
    # Glossary of terms, then the reference list with a filter by kind.
    with ui.section(txt.REF_TITLE, txt.REF_TEXT.format(
            example=references.parenthetical("yahoo_ccf")), "data-refs", boxed=False):
        terms = "".join(f"<div><b>{escape(t)}</b><span>{escape(x)}</span></div>"
                        for t, x in txt.REF_TERMS)
        st.html(f'<div class="crt-terms">{terms}</div>')
        last = queries.freshness()["last_update"]
        retrieved = "—" if last is None else \
            f"{_local(last):%B} {_local(last).day}, {_local(last).year}"  # APA 7
        st.session_state.setdefault(REF_KEY, "all")
        kind = st.pills("Show", list(txt.REF_KINDS), format_func=txt.REF_KINDS.get, key=REF_KEY,
                        label_visibility="collapsed") or "all"
        # References of the chosen kind, with the pages that cite them.
        refs = [r for r in references.REFERENCES if kind == "all" or r.kind == kind]
        usage = dl.reference_usage([r.key for r in refs], _page_sources())
        st.html(f'<p class="crt-source">{escape(txt.REF_COUNT.format(shown=len(refs), total=len(references.REFERENCES)))}</p>')
        rows = "".join(
            f'<li><span>{_md_italics(references.entry(r.key).format(retrieved=retrieved))}</span>'
            f'<span class="crt-refs__used">{escape(_used_on(r.key, usage))}</span></li>'
            for r in refs)
        head = "".join(f"<span>{escape(h)}</span>" for h in txt.REF_HEAD)
        st.html(f'<div class="crt-refs"><div class="crt-refs__head">{head}</div><ol>{rows}</ol></div>')
        # Plain-text version to copy and the table of weather locations.
        with st.expander(txt.REF_COPY):
            plain = "\n".join(references.entry(r.key).format(retrieved=retrieved).replace("*", "")
                              for r in refs)
            st.code(plain, language=None, wrap_lines=True)
        with st.expander(txt.REF_POINTS):
            pts = queries.weather_points()
            st.dataframe(pd.DataFrame({
                "Location": pts["name"], "Country": pts["country"].map(queries.COUNTRIES),
                "Lat": pts["lat"], "Lon": pts["lon"]}), hide_index=True, width="stretch")
            st.html(f'<p class="crt-source">{escape(txt.REF_POINTS_TEXT)}</p>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def main() -> None:
    """Build the page in mockup order; sections that need data are skipped on an empty database."""
    # Sections in page order; without data only pipeline, update, limits and sources.
    render_head()
    _jump_to_limits()
    o = _overview()
    render_pipeline(o)
    render_update(o)
    if o.empty or o["rows"].sum() == 0:
        ui.empty_state(txt.NO_DATA)
    else:
        render_coverage(o)
        render_overview(o)
        render_quality(o)
        render_export()
    render_limits()
    render_references()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
main()
