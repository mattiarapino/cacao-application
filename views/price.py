"""Price page, built after mockup Price V2 and Technischer_Plan_Price.md.

Answers the buyer's question: how did the price move, how risky is it, and can I
trust the data? Sections in page order: head, settings, key figures, price chart
with events, contract rolls and purchases, event table, purchases, volatility,
month-by-month heatmap, cross-check with the IMF price.

Stories: R2-S1, R2-S3, R3-S1, R3-S6, R3-S7, R3-S8, R4-S1, R4-S5, R4-S6, R4-S7, R1-S2.
Data only through cocoa_risk/queries.py, calculations in cocoa_risk/price_logic.py,
fixed texts in cocoa_risk/content_price.py, layout pieces from cocoa_risk/ui.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_risk import charts, config, queries, references, state, ui
from cocoa_risk import content_price as txt
from cocoa_risk import formatting as fmt
from cocoa_risk import price_logic as pl

C = config.CHART_COLORS
P = config.PALETTE
PAGE = "price"
SCALE_KEY = "crt_price_scale"
LAYERS_KEY = "crt_price_layers"
HEAT_VIEW_KEY = "crt_price_heatmap_view"
CUSTOM_START_KEY = "crt_price_custom_start"
CUSTOM_END_KEY = "crt_price_custom_end"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _page_exists(page: str) -> bool:
    """True if the page is registered in the navigation (config.NAV_ITEMS)."""
    return any(item["file"] == page for item in config.NAV_ITEMS)


# ---------- Cached helpers (simple parameters only) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _volatility_all() -> pd.Series:
    """30-day volatility of the whole USD history (rolls left out, decision P1)."""
    return pl.volatility(queries.price())


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _heat(currency: str, first_year: int, last_year: int, view: str) -> dict:
    """Month-by-month table for the heatmap."""
    return pl.monthly_table(queries.price(currency=currency), first_year, last_year, view)


# ---------- 1. Head ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_head() -> None:
    """Kicker, title and one sentence (R1, R3-S8)."""
    ui.page_head(txt.KICKER, txt.TITLE, txt.INTRO)


# ---------- 2. Settings ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _custom_range(first_day: date, last_day: date) -> tuple[date | None, date, bool]:
    """Two date fields for the period "Custom" (decision P2).

    Returns:
        (start, end, ok). If the start is not before the end, ok is False and the
        last 5 years are used instead, so the page never breaks (R4-S1).
    """
    # Default: the last 5 years, never before the first price.
    default_start = state.period_range("5Y", last_day)[0]
    st.session_state.setdefault(CUSTOM_START_KEY, max(default_start, first_day))
    st.session_state.setdefault(CUSTOM_END_KEY, last_day)
    start = st.date_input(txt.CUSTOM_FROM, key=CUSTOM_START_KEY, min_value=first_day,
                          max_value=last_day, format="DD.MM.YYYY", width=150)
    end = st.date_input(txt.CUSTOM_TO, key=CUSTOM_END_KEY, min_value=first_day,
                        max_value=last_day, format="DD.MM.YYYY", width=150)
    # Start must be before end; otherwise fall back to 5 years and report it.
    if not start or not end or start >= end:
        return (*state.period_range("5Y", last_day), False)
    return start, end, True


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_settings(first_day: date, last_day: date) -> dict:
    """Settings bar: period and currency (shared across pages), scale, chart layers (R4-S1, R4-S7).

    Returns:
        Dict with period, start, end, currency, scale, layers.
    """
    # Defaults: linear scale, all layers on.
    st.session_state.setdefault(SCALE_KEY, "Linear")
    st.session_state.setdefault(LAYERS_KEY, list(txt.LAYERS))
    with ui.settings_bar(PAGE):
        # Period and currency are shared with other pages, scale and layers are local.
        period = state.shared_segmented("period", txt.PERIODS, PAGE, label="Period",
                                        default=txt.DEFAULT_PERIOD)
        currency = state.shared_segmented("currency", txt.CURRENCIES, PAGE, label="Currency")
        scale = st.segmented_control("Scale", txt.SCALES, key=SCALE_KEY, required=True)
        layers = st.pills("Show on chart", txt.LAYERS, key=LAYERS_KEY, selection_mode="multi")
        custom_ok = True
        if period == "CUSTOM":
            start, end, custom_ok = _custom_range(first_day, last_day)
        else:
            start, end = state.period_range(period, last_day)
    if not custom_ok:
        ui.empty_state(txt.CUSTOM_ORDER)
    return {"period": period, "start": start, "end": end, "currency": currency,
            "scale": scale or "Linear", "layers": layers or []}


# ---------- 3. Key figures ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_kpis(stats: dict, period: str, currency: str) -> None:
    """Four key figures of the chosen period and currency (R3-S7)."""
    ui.metric_row([
        ui.Metric(txt.KPI_LAST, fmt.fmt_price(stats["last"], currency),
                  fmt.fmt_day(stats["last_date"])),
        ui.Metric(txt.KPI_CHANGE.format(period=txt.PERIOD_NAMES[period]),
                  fmt.fmt_pct(stats["change_pct"]),
                  f"from {fmt.fmt_price(stats['first'], currency)} on {fmt.fmt_day(stats['first_date'])}"),
        ui.Metric(txt.KPI_HIGH, fmt.fmt_price(stats["high"], currency),
                  fmt.fmt_day(stats["high_date"])),
        ui.Metric(txt.KPI_LOW, fmt.fmt_price(stats["low"], currency),
                  fmt.fmt_day(stats["low_date"])),
    ], key=PAGE)


# ---------- 4. Price chart ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _price_figure(df: pd.DataFrame, evts: list[pl.Event], buys: dict | None, show_rolls: bool,
                  scale: str, currency: str) -> go.Figure:
    """Daily closes as a plain line with numbered events, roll lines and purchases (R3-S1)."""
    unit = fmt.price_unit(currency)
    change = pl.daily_change_pct(df)
    # The date is the title of the hover box (xaxis hoverformat), so the line only adds
    # price and daily change.
    hover = [fmt.fmt_price(v, currency)
             + ("" if np.isnan(c) else f" · {fmt.fmt_pct(c)} vs. day before")
             for v, c in zip(df["close"], change)]
    fig = go.Figure(go.Scatter(
        x=df["date"], y=df["close"], mode="lines", name="Cocoa futures (CC=F), daily close",
        line={"color": C["main"], "width": 1.4}, text=hover,
        hovertemplate="%{text}<extra></extra>",
    ))
    lo, hi = float(df["close"].min()), float(df["close"].max())
    if buys is not None:
        bought = buys["rows"]["price"]
        lo, hi = min(lo, float(bought.min())), max(hi, float(bought.max()))
    for e in evts:
        fixed = e.kind == "fixed"
        source = f" ({references.parenthetical(e.source_key)})" if e.source_key else ""
        fig.add_annotation(
            x=pd.Timestamp(e.date), y=e.price, text=f"<b>{e.n}</b>", showarrow=True,
            arrowhead=0, arrowwidth=1, arrowcolor=C["minor"], ax=0,
            ay=34 if e.kind == "low" else -34,
            bgcolor=C["main"] if fixed else P["white"], bordercolor=C["main"], borderwidth=1.5,
            borderpad=2, font={"color": P["white"] if fixed else C["main"], "size": 12},
            hovertext=f"{fmt.fmt_day(e.date)}: {e.text}{source}",
        )
    if show_rolls:
        rolls = df[df["is_roll_jump"] == 1]
        if not rolls.empty:
            jumps = change[rolls.index]
            # One dashed vertical line per roll (team feedback: triangles of nearby rolls
            # fused into one); None breaks the line between two rolls.
            xs, ys, texts = [], [], []
            for d, dd, j in zip(rolls["date"], rolls["date"].dt.date, jumps):
                label = f"{fmt.fmt_day(dd)} · {fmt.fmt_pct(j)}. {txt.ROLL_HOVER}"
                xs += [d, d, None]
                ys += [0, 1, None]
                texts += [label, label, None]
            fig.add_trace(go.Scatter(
                x=xs, y=ys, yaxis="y2", mode="lines",
                name="Contract roll, jump is technical",
                line={"color": C["minor"], "width": 1.2, "dash": "dash"},
                text=texts, hovertemplate="%{text}<extra></extra>",
            ))
    if buys is not None:
        rows = buys["rows"]
        fig.add_trace(go.Scatter(
            x=rows["date"], y=rows["price"], mode="markers", name="My purchase",
            marker={"symbol": "diamond", "size": 10, "color": C["second"],
                    "line": {"color": P["white"], "width": 1}},
            text=[f"Purchase {fmt.fmt_day(d)} · {fmt.fmt_int(q)} t at {fmt.fmt_price(v, currency)}"
                  for d, q, v in zip(rows["date"].dt.date, rows["quantity_t"], rows["price"])],
            hovertemplate="%{text}<extra></extra>",
        ))
        fig.add_hline(y=buys["average"], line={"color": C["second"], "width": 1.2, "dash": "dash"})
        # Label right of the plot area, so it never covers the price line.
        fig.add_annotation(xref="paper", x=1.005, xanchor="left", y=buys["average"],
                           showarrow=False,
                           text=f"{txt.AVG_LABEL}<br><b>{fmt.fmt_int(buys['average'])}</b>",
                           align="left", font={"color": C["second"], "size": 12})
        # Invisible legend entry for the dashed average line.
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="My average purchase price",
                                 line={"color": C["second"], "dash": "dash"}, hoverinfo="skip"))
    charts.base_layout(fig, y_title=unit, height=440)
    if scale == "Log":
        fig.update_yaxes(type="log", range=[np.log10(lo * 0.8), np.log10(hi * 1.25)])
    else:
        pad = (hi - lo) * 0.14 or hi * 0.05
        fig.update_yaxes(range=[max(0.0, lo - pad), hi + pad])
    fig.update_layout(
        yaxis2={"overlaying": "y", "range": [0, 1], "visible": False, "fixedrange": True},
        margin={"r": 84 if buys is not None else 16},
        # Roll and purchase marks join the hover box only when the mouse is close to
        # them (a few pixels), not weeks away.
        hoverdistance=6,
        showlegend=True,
        legend={"orientation": "h", "x": 0, "y": -0.12, "yanchor": "top",
                "font": {"size": 12, "color": P["verde"]}},
    )
    fig.update_xaxes(hoverformat="%d %b %Y")
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_price_chart(df: pd.DataFrame, s: dict, evts: list[pl.Event], buys: dict | None) -> None:
    """Chart 1: price history with events, contract rolls and purchases (R3-S1, R2-S1, R4-S5)."""
    # Title with the first and last month of the shown period.
    title = txt.PRICE_TITLE.format(start=fmt.fmt_month(df["date"].iloc[0]),
                                   end=fmt.fmt_month(df["date"].iloc[-1]),
                                   unit=fmt.price_unit(s["currency"]))
    with ui.section(title, txt.PRICE_TEXT, "price-chart"):
        # Chart, its sources and the notes and tables of the active layers.
        fig = _price_figure(df, evts, buys, txt.LAYER_ROLLS in s["layers"], s["scale"],
                            s["currency"])
        charts.show(fig, "crt-price-chart-main")
        keys = ["yahoo_ccf"] + (["fred_dexszus"] if s["currency"] == "CHF" else [])
        extra = " ".join(([txt.PRICE_EXTRA_CHF] if s["currency"] == "CHF" else [])
                         + ([txt.PRICE_EXTRA_BUYS] if buys is not None else []))
        ui.source_line(keys, extra)
        if txt.LAYER_ROLLS in s["layers"]:
            ui.limit_note(txt.ROLL_NOTE)
        if txt.LAYER_EVENTS in s["layers"]:
            render_events(evts, s["currency"])
        if txt.LAYER_BUYS in s["layers"]:
            render_purchases(buys, s["currency"])


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_events(evts: list[pl.Event], currency: str) -> None:
    """Table of the numbered events.

    A filled square marks a fixed text with source, an empty one a value found in the data.
    """
    if not evts:
        ui.empty_state(txt.NO_EVENTS)
        return
    rows = []
    # One table row per numbered event: date, price and what happened.
    for e in evts:
        cls = "crt-num crt-num--fixed" if e.kind == "fixed" else "crt-num"
        what = (f"Fixed text · {references.parenthetical(e.source_key)}" if e.source_key
                else txt.EVENT_FOUND)
        rows.append(f'<tr><td class="crt-num-col"><span class="{cls}">{e.n}</span></td>'
                    f'<td class="crt-date-col">{escape(fmt.fmt_day(e.date))}</td>'
                    f'<td>{escape(e.text)}<small>{escape(what)}</small></td>'
                    f'<td class="crt-price-col">{escape(fmt.fmt_price(e.price, currency))}</td>'
                    '</tr>')
    # Table head and body, then the sources of the fixed events.
    head = "".join(f'<th class="{c}">{escape(h)}</th>' for h, c in
                   zip(txt.EVENTS_HEAD, ("crt-num-col", "crt-date-col", "", "crt-price-col")))
    st.html(f'<table class="crt-events"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')
    # Each fixed event already cites its source in its row, so no second source line.
    st.html(f'<p class="crt-source">{escape(txt.EVENTS_SOURCES)}</p>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_purchases(buys: dict | None, currency: str) -> None:
    """Purchases in the period against today's price (R4-S5)."""
    if buys is None:
        ui.empty_state(txt.NO_BUYS)
    else:
        # Number and average of the purchases against today's close.
        cheaper = buys["diff_pct"] < 0
        ui.metric_row([
            ui.Metric(txt.BUYS_LABEL, f"{buys['count']} · {fmt.fmt_int(buys['tonnes'])} t",
                      " · ".join(f"{fmt.fmt_day(d)}: {fmt.fmt_int(q)} t" for d, q in
                                 zip(buys["rows"]["date"].dt.date, buys["rows"]["quantity_t"]))),
            ui.Metric(txt.BUYS_AVG, fmt.fmt_price(buys["average"], currency), txt.BUYS_WEIGHTED),
            ui.Metric(txt.BUYS_TODAY, fmt.fmt_price(buys["last_close"], currency), ""),
            ui.Metric(txt.BUYS_DIFF, fmt.fmt_pct(buys["diff_pct"]),
                      txt.BUYS_CHEAPER if cheaper else txt.BUYS_DEARER),
        ], key="buys")
    if _page_exists(txt.PROCUREMENT_PAGE):
        st.page_link(txt.PROCUREMENT_PAGE, label=txt.PROCUREMENT_LINK)


# ---------- 5. Volatility ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_volatility(s: dict) -> None:
    """30-day volatility as a yearly rate, with the median since 2000 as a fixed yardstick."""
    with ui.section(txt.VOL_TITLE, txt.VOL_TEXT, "price-vol"):
        # Volatility of all days (for the median), cut to the chosen period.
        vol_all = _volatility_all()
        lo = pd.Timestamp(s["start"]) if s["start"] is not None else vol_all.index.min()
        vol = vol_all[(vol_all.index >= lo) & (vol_all.index <= pd.Timestamp(s["end"]))]
        median = pl.volatility_median(vol_all)
        if vol.empty or median is None:
            ui.empty_state(txt.VOL_NO_DATA)
            return
        # Line with hover text, dashed median line as a fixed yardstick.
        text = [f"{fmt.fmt_day(d)} · {v:.1f} % per year · {v / median:.1f}× the median"
                for d, v in zip(vol.index.date, vol)]
        fig = go.Figure(go.Scatter(x=vol.index, y=vol, mode="lines", name="30-day volatility",
                                   line={"color": C["main"], "width": 1.4}, text=text,
                                   hovertemplate="%{text}<extra></extra>"))
        fig.add_hline(y=median, line={"color": C["second"], "width": 1.2, "dash": "dash"})
        fig.add_annotation(xref="paper", x=1.005, xanchor="left", y=median, showarrow=False,
                           align="left", font={"color": C["second"], "size": 12},
                           text=f"{txt.VOL_MEDIAN}<br><b>{median:.0f} %</b>")
        # Shared style, then the chart and its source.
        charts.base_layout(fig, y_title="% per year", y_format=".0f", height=300)
        fig.update_layout(margin={"r": 70})
        fig.update_yaxes(rangemode="tozero", ticksuffix=" %")
        fig.update_xaxes(hoverformat="%d %b %Y")
        charts.show(fig, "crt-price-chart-vol")
        ui.source_line(["yahoo_ccf"], txt.VOL_EXTRA.format(first_year=vol_all.index[0].year))


# ---------- 6. Month by month ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _heat_figure(heat: dict, view: str, currency: str) -> go.Figure:
    """Heatmap year x month with the value in every cell; "Avg" row in the change view."""
    # Years x months table; cell labels in % change or price.
    table = heat["table"]
    z = table.to_numpy(dtype=float)
    years = [str(y) for y in table.index]
    partial = heat["partial"]
    fmt_cell = (lambda v: f"{v:+.0f}".replace("-", "−")) if view == "change" else fmt.fmt_int
    cells, hover = [], []
    # Cell text and hover text for every month.
    for y, row in zip(table.index, z):
        cells.append([])
        hover.append([])
        for m, v in enumerate(row, start=1):
            mark = "*" if partial == (y, m) else ""  # the running month is not complete yet
            cells[-1].append("" if np.isnan(v) else fmt_cell(v) + mark)
            label = f"{pl.MONTHS[m - 1]} {y}"
            if np.isnan(v):
                value = "no data"
            elif view == "change":
                value = f"{fmt.fmt_pct(v)} vs. month before"
            else:
                value = fmt.fmt_price(v, currency)
            hover[-1].append(f"{label}: {value}" + (" (so far)" if mark else ""))
    # Change view: one extra row with the average change per calendar month.
    if view == "change" and heat["avg"] is not None:
        z = np.vstack([z, heat["avg"].to_numpy(dtype=float)])
        years.append("Avg")
        cells.append(["" if np.isnan(v) else f"{v:+.1f}".replace("-", "−") for v in heat["avg"]])
        hover.append([f"Avg {m}: {fmt.fmt_pct(v)} over {n} years" if n else f"Avg {m}: no data"
                      for m, v, n in zip(pl.MONTHS, heat["avg"], heat["counts"])])
    # Diverging colours for changes (around 0), one-sided colours for prices.
    if view == "change":
        scale = [[0, C["second"]], [0.5, P["white"]], [1, C["main"]]]
        # Fixed scale ±20 %, so a single extreme month (2024) does not wash out all other colours.
        zkw = {"zmin": -20, "zmax": 20, "zmid": 0}
    else:
        scale = [[0, P["white"]], [1, C["main"]]]
        zkw = {}
    fig = go.Figure(go.Heatmap(
        z=z, x=list(pl.MONTHS), y=years, text=cells, texttemplate="%{text}",
        customdata=hover, hovertemplate="%{customdata}<extra></extra>",
        colorscale=scale, showscale=False, xgap=2, ygap=2, textfont={"size": 11}, **zkw,
    ))
    # Shared style; months on top, years from top to bottom.
    charts.base_layout(fig, hovermode="closest", height=56 + 28 * len(years))
    fig.update_layout(margin={"t": 32, "b": 8, "l": 48})
    fig.update_xaxes(side="top", linecolor=P["white"], ticks="", fixedrange=True)
    fig.update_yaxes(autorange="reversed", gridcolor=P["white"], linecolor=P["white"],
                     type="category", tickformat="", fixedrange=True)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_heatmap(start: date | None, end: date, currency: str, first_data_year: int) -> None:
    """Monthly means as a year x month heatmap; only this part reruns when its view changes."""
    try:
        with ui.section(txt.HEAT_TITLE, txt.HEAT_TEXT, "price-heat"):
            # View toggle (change or price) and the years to show (at least 5).
            st.session_state.setdefault(HEAT_VIEW_KEY, "change")
            first, last = pl.heatmap_years(start, end, first_data_year)
            with st.container(horizontal=True, vertical_alignment="center"):
                view = st.segmented_control("View", list(txt.HEAT_VIEWS), key=HEAT_VIEW_KEY,
                                            format_func=txt.HEAT_VIEWS.get, required=True,
                                            label_visibility="collapsed")
            view = view or "change"
            heat = _heat(currency, first, last, view)
            if heat["table"].empty:
                ui.empty_state(txt.NO_DATA)
                return
            # Caption with years, unit and view.
            n = last - first + 1
            what = ", change in %" if view == "change" else ", monthly mean"
            caption = txt.HEAT_CAPTION.format(first=first, last=last,
                                              unit=fmt.price_unit(currency), what=what)
            if start is not None and start.year > first:
                caption += txt.HEAT_EXTENDED
            st.html(f'<p class="crt-source">{escape(caption)}</p>')
            charts.show(_heat_figure(heat, view, currency), "crt-price-chart-heatmap")
            # Note on the running month, sources and limit note.
            partial = heat["partial"]
            part = (txt.HEAT_PARTIAL.format(month="* " + fmt.fmt_month(date(*partial, 1)))
                    if partial else "")
            keys = ["yahoo_ccf"] + (["fred_dexszus"] if currency == "CHF" else [])
            ui.source_line(keys, txt.HEAT_EXTRA.format(partial=part).strip())
            if view == "change":
                ui.limit_note(txt.HEAT_LIMIT.format(n=n))
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# ---------- 7. Cross-check ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _crosscheck_figure(xc: pd.DataFrame, currency: str) -> go.Figure:
    """Two panels with one time axis: both monthly prices on top, their difference below."""
    # Top panel: monthly futures mean and IMF price.
    unit = fmt.price_unit(currency)
    fig = charts.two_panels(300, 170)
    months = [fmt.fmt_month(m) for m in xc["month"]]
    fig.add_trace(go.Scatter(
        x=xc["month"], y=xc["ccf_mean"], mode="lines", name=txt.XC_CCF,
        line={"color": C["main"], "width": 1.6},
        text=[f"{m} · CC=F {fmt.fmt_price(v, currency)} · difference {fmt.fmt_pct(d)}"
              for m, v, d in zip(months, xc["ccf_mean"], xc["diff_pct"])],
        hovertemplate="%{text}<extra></extra>"), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=xc["month"], y=xc["imf"], mode="lines+markers", name=txt.XC_IMF,
        line={"color": C["second"], "width": 1.2, "dash": "dash"}, marker={"size": 4},
        text=[f"IMF {fmt.fmt_price(v, currency)}" for v in xc["imf"]],
        hovertemplate="%{text}<extra></extra>"), row=1, col=1)
    # Bottom panel: difference in %, bars outside ±10 % are dark.
    outside = xc["diff_pct"].abs() > 10
    fig.add_trace(go.Bar(
        x=xc["month"], y=xc["diff_pct"], name="Difference",
        marker={"color": [C["main"] if o else C["minor"] for o in outside]},
        text=[f"{m} · {fmt.fmt_pct(d)}" for m, d in zip(months, xc["diff_pct"])],
        textposition="none", hovertemplate="%{text}<extra></extra>", showlegend=False),
        row=2, col=1)
    for y in (10, -10):
        fig.add_hline(y=y, line={"color": C["minor"], "width": 1, "dash": "dot"}, row=2, col=1)
    # Shared style; the y range of the difference is symmetric.
    charts.base_layout(fig, y_title=unit, height=470, hovermode="x unified")
    limit = max(40.0, float(xc["diff_pct"].abs().max()) * 1.1)
    fig.update_yaxes(ticksuffix=" %", tickformat="+.0f", range=[-limit, limit], row=2, col=1)
    fig.add_annotation(xref="paper", yref="y2 domain", x=0, y=1, xanchor="left",
                       yanchor="bottom", yshift=4, showarrow=False, text=f"<b>{txt.XC_DIFF}</b>",
                       font={"size": 12, "color": P["vinho"]})
    fig.update_xaxes(hoverformat="%b %Y")
    fig.update_layout(showlegend=True, legend={"orientation": "h", "x": 0, "y": 1.02,
                                               "yanchor": "bottom", "font": {"size": 12}},
                      margin={"t": 40})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_crosscheck(s: dict) -> None:
    """Chart 4: CC=F against the IMF cocoa price, always at least 12 months (R2-S3, R4-S6)."""
    with ui.section(txt.XC_TITLE, txt.XC_TEXT, "price-xcheck", boxed=False):
        # All months and the months of the period, with the summary figures.
        xc_all = queries.price_vs_imf()
        xc_period = pl.crosscheck_period(xc_all, s["start"], s["end"])
        stats = pl.crosscheck_stats(xc_all, xc_period)
        if stats is None or xc_period.empty:
            ui.empty_state(txt.XC_NO_DATA)
            return
        ui.metric_row([
            ui.Metric(txt.XC_MEAN.format(since=2015), fmt.fmt_pct_abs(stats["mean_abs"]),
                      txt.XC_MEAN_NOTE.format(within=stats["within_band"],
                                              months=stats["months_since"])),
            ui.Metric(txt.XC_LARGEST, fmt.fmt_pct(stats["largest"]),
                      fmt.fmt_month(stats["largest_month"])),
            ui.Metric(txt.XC_LATEST, fmt.fmt_pct(stats["latest"]),
                      txt.XC_LATEST_NOTE.format(month=fmt.fmt_month(stats["latest_month"]))),
        ], key="xcheck")
        # Chart in the chosen currency, sources, table and CSV download.
        xc = pl.crosscheck_in_currency(xc_period, queries.fx_chf_per_usd(), s["currency"])
        with st.container(key="crt-box-price-xcheck"):
            st.html(f'<p class="crt-hint">{escape(txt.XC_MONTHS.format(n=len(xc)))}</p>')
            charts.show(_crosscheck_figure(xc, s["currency"]), "crt-price-chart-xcheck")
            keys = ["yahoo_ccf", "imf_cocoa"] + (["fred_dexszus"] if s["currency"] == "CHF" else [])
            ui.source_line(keys, txt.XC_EXTRA)
            with st.expander(txt.XC_TABLE):
                unit = fmt.price_unit(s["currency"])
                table = pd.DataFrame({
                    "Month": [fmt.fmt_month(m) for m in xc["month"]],
                    f"CC=F [{unit}]": xc["ccf_mean"].round(0),
                    f"IMF [{unit}]": xc["imf"].round(0),
                    "Difference [%]": xc["diff_pct"].round(1),
                })
                st.dataframe(table, hide_index=True, width="stretch", column_config={
                    f"CC=F [{unit}]": st.column_config.NumberColumn(format="localized"),
                    f"IMF [{unit}]": st.column_config.NumberColumn(format="localized"),
                    "Difference [%]": st.column_config.NumberColumn(format="%+.1f"),
                })
                st.download_button(txt.XC_DOWNLOAD, pl.crosscheck_csv(xc, s["currency"]),
                                   file_name=txt.XC_FILE.format(day=s["end"].isoformat()),
                                   mime="text/csv", icon=":material/download:",
                                   key="crt-price-xcheck-csv")
        st.html(f'<p class="crt-explain">{txt.XC_WHY}</p>')


# ---------- Page ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def main() -> None:
    """Build the page in mockup order."""
    # Head; without any price data the page stops here.
    render_head()
    last_day = queries.last_price_date()
    if last_day is None:
        ui.empty_state(txt.NO_DATA_AT_ALL)
        return
    # Settings, then the prices of the chosen period and currency.
    all_prices = queries.price()
    first_day = all_prices["date"].iloc[0].date()
    s = render_settings(first_day, last_day)
    df = queries.price(s["start"], s["end"], s["currency"])
    stats = pl.period_stats(df)
    if stats is None:
        ui.empty_state(txt.NO_DATA)
        return
    # Key figures, events and purchases for the chart.
    render_kpis(stats, s["period"], s["currency"])
    evts = (pl.events(df, txt.FIXED_EVENTS, txt.EVENT_HIGH, txt.EVENT_LOW)
            if txt.LAYER_EVENTS in s["layers"] else [])
    buys = None
    if txt.LAYER_BUYS in s["layers"]:
        buys = pl.purchase_summary(queries.purchases(), queries.fx_chf_per_usd(), stats["last"],
                                   s["currency"], s["start"], s["end"])
    # Sections in page order.
    render_price_chart(df, s, evts, buys)
    render_volatility(s)
    render_heatmap(s["start"], s["end"], s["currency"], first_day.year)
    render_crosscheck(s)
    if _page_exists(txt.DATA_PAGE):
        with st.container(key="crt-price-bottom"):
            st.page_link(txt.DATA_PAGE, label=txt.DATA_LINK, icon=":material/arrow_forward:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
main()
