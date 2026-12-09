"""Model page (R5): our own random forest that forecasts next month's price swing.

Sections in page order: head with the 4 steps, settings (period, currency),
1 how it works, 2 today's forecast with risk zones, 3 forecast vs. actual swing
over time, 4 drivers (permutation importance), 5 model vs. simple rules,
6 model details with retrain button, foot.

Stories: R5-S1 to R5-S9, R3-S5, R4-S7, R1-S2.
Model and test in cocoa_risk/model_logic.py, trained and cached through
queries.model_results(), fixed texts in cocoa_risk/content_model.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_risk import charts, config, queries, state, ui
from cocoa_risk import content_model as txt
from cocoa_risk import formatting as fmt
from cocoa_risk import model_logic as ml

C = config.CHART_COLORS
P = config.PALETTE
PAGE = "model"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _pct(value: float) -> str:
    """Swing in %, e.g. "±11.3 %"."""
    return f"±{value:.1f} %"


# ---------- Head and settings ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_head() -> None:
    """Kicker, title, one sentence and the row of 4 steps (R1)."""
    ui.page_head(txt.KICKER, txt.TITLE, txt.INTRO)
    ui.step_row(txt.STEPS)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_settings(last_day: date) -> dict:
    """Period of the history chart and currency (both shared with the other pages)."""
    with ui.settings_bar(PAGE):
        period = state.shared_segmented("period", txt.PERIODS, PAGE, label="Period",
                                        default=txt.DEFAULT_PERIOD)
        cur = state.shared_segmented("currency", txt.CURRENCIES, PAGE, label="Currency",
                                     format_func=str)
    start, end = state.period_range(period, last_day)
    return {"period": period, "start": start, "end": end, "cur": cur}


# ---------- 2. Today ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _zone_figure(r: dict, history_max: float) -> go.Figure:
    """Bar with the three risk zones and today's forecast as a line."""
    # Three coloured zones (low, medium, high) from the thirds of all past swings.
    lo, hi = r["level_bounds"]
    top = max(history_max, r["swing"] * 1.15)
    fig = go.Figure()
    for (x0, x1), name, color in zip([(0, lo), (lo, hi), (hi, top)], ml.LEVELS,
                                     [P["areia"], P["bege"], P["verde"]]):
        fig.add_shape(type="rect", x0=x0, x1=x1, y0=0, y1=1, fillcolor=color, line_width=0,
                      layer="below")
        fig.add_annotation(x=(x0 + x1) / 2, y=0.5, text=name, showarrow=False,
                           font={"color": P["white"] if name == "High" else P["vinho"], "size": 12})
    # Today's forecast as a vertical line with its value on top.
    fig.add_shape(type="line", x0=r["swing"], x1=r["swing"], y0=-0.25, y1=1.25,
                  line={"color": C["main"], "width": 3})
    fig.add_annotation(x=r["swing"], y=1.25, yanchor="bottom", showarrow=False,
                       text=f"<b>Today {_pct(r['swing'])}</b>", font={"color": C["main"]})
    # Shared style; no y axis, x axis in %.
    charts.base_layout(fig, y_format="", height=130, hovermode=False)
    fig.update_xaxes(range=[0, top], ticksuffix=" %", title=None)
    fig.update_yaxes(visible=False, range=[-0.3, 1.8])
    fig.update_layout(margin={"l": 10, "r": 10, "t": 10, "b": 30})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_today(r: dict, s: dict) -> None:
    """Today's forecast as key figures, a price range and the risk zone bar (R5-S8).

    Args:
        r: Model results from queries.model_results().
        s: Settings from render_settings (currency for the price range).
    """
    ui.anchor("crt-model-today")
    with ui.section(txt.TODAY_TITLE, txt.TODAY_TEXT, "model-today"):
        prices = queries.price(currency=s["cur"])
        last = float(prices["close"].iloc[-1]) if not prices.empty else float("nan")
        unit = fmt.price_unit(s["cur"])
        sw = r["swing"] / 100
        first_year = str(r["first_row"].year)
        ui.metric_row([
            ui.Metric(txt.KPI_SWING, _pct(r["swing"]), txt.KPI_SWING_NOTE),
            ui.Metric(txt.KPI_RANGE, f"{fmt.fmt_int(last * (1 - sw))}–{fmt.fmt_int(last * (1 + sw))} "
                      f"{unit}", f"from {fmt.fmt_int(last)} {unit}; {txt.KPI_RANGE_NOTE}"),
            ui.Metric(txt.KPI_LEVEL, r["level"], txt.KPI_LEVEL_NOTE.format(first=first_year)),
            ui.Metric(txt.KPI_DATA, fmt.fmt_day(r["as_of"].date()),
                      txt.KPI_DATA_NOTE.format(rows=fmt.fmt_int(r["train_rows"]))),
        ], key="model")
        st.html(f'<p class="crt-intro">{escape(txt.LEVEL_SENTENCE[r["level"]])}</p>')
        # 98th percentile, not the maximum: one extreme month would squeeze the zones.
        history_max = float(ml.swing_from_vol(r["pred"]["actual"]).quantile(0.98))
        charts.show(_zone_figure(r, history_max), key="model-zones")
        ui.source_line(["yahoo_ccf"], txt.ZONE_EXTRA.format(first=first_year,
                                                            naive=_pct(r["swing_naive20"])),
                       label="Source")
        ui.limit_note(txt.TODAY_LIMIT)


# ---------- 1. How it works ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_how(r: dict) -> None:
    """Three cards that explain the model in plain words, filled with live numbers (R5-S1, R5-S2)."""
    ui.anchor("crt-model-how")
    ui.section_title(txt.HOW_TITLE, txt.HOW_TEXT)
    # Numbers for the three explanation cards.
    values = {"first": r["first_row"].year, "n": len(ml.FEATURES), "trees": ml.N_TREES,
              "swing": _pct(r["swing"])}
    cards = "".join(
        f'<div class="crt-trio__card"><div class="crt-trio__head"><span>Step</span>'
        f'<span class="crt-trio__num">0{i}</span></div><h3>{escape(title)}</h3>'
        f'<p>{escape(text.format(**values))}</p></div>'
        for i, (title, text) in enumerate(txt.HOW_STEPS, start=1))
    st.html(f'<div class="crt-trio">{cards}</div>')


# ---------- 6. Model details ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_details(r: dict) -> None:
    """Technical fact sheet of the model plus a button that retrains it (R5-S7)."""
    import sklearn  # only for the version number; imported late like in model_logic

    ui.anchor("crt-model-details")
    with ui.section(txt.DETAILS_TITLE, txt.DETAILS_TEXT, "model-details"):
        # Technical fact sheet: training time, library version, settings.
        at = r["trained_at"].tz_convert(config.LOCAL_TZ)
        values = {"sklearn": sklearn.__version__, "trees": ml.N_TREES, "leaf": ml.MIN_LEAF,
                  "seed": ml.SEED, "h": ml.HORIZON, "n": len(ml.FEATURES),
                  "rows": fmt.fmt_int(r["train_rows"]), "first": fmt.fmt_day(r["first_row"].date()),
                  "last": fmt.fmt_day(r["trained_until"].date()), "t0": r["test_years"][0],
                  "t1": r["test_years"][1], "days": fmt.fmt_int(len(r["pred"])),
                  "at": f"{fmt.fmt_day(at.date())}, {at:%H:%M}", "sec": f"{r['train_seconds']:.1f}"}
        rows = "".join(f"<tr><td>{escape(k)}</td><td>{escape(v.format(**values))}</td></tr>"
                       for k, v in txt.DETAILS_ROWS)
        st.html(f'<table class="crt-table"><tbody>{rows}</tbody></table>')
        # Retrain: empty the cached model and run the page again.
        if st.button(txt.RETRAIN, icon=":material/model_training:", key="crt_model_retrain"):
            queries.model_results.clear()
            st.session_state["crt_model_retrained"] = True
            st.rerun()
        if st.session_state.pop("crt_model_retrained", False):
            st.toast(txt.RETRAINED, icon=":material/check:")  # same as Procurement


# ---------- 3. History ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _history_figure(prices: pd.DataFrame, pred: pd.DataFrame, cur: str) -> go.Figure:
    """Price on top; below, actual swing vs. forecast vs. the 20-day rule on one time axis."""
    # Top panel: cocoa price.
    fig = charts.two_panels(230, 230)
    fig.add_trace(go.Scatter(x=prices["date"], y=prices["close"], name=f"Cocoa ({cur}/t)",
                             line={"color": C["main"], "width": 1.5}, showlegend=False,
                             hovertemplate="%{y:,.0f}"), row=1, col=1)
    # Bottom panel: actual swing, model forecast and the simple rule.
    lines = [("actual", txt.HIST_ACTUAL, C["minor"], "solid", 1.5),
             ("naive20", txt.HIST_NAIVE, C["second"], "dot", 1.2),
             ("rf", txt.HIST_FORECAST, C["main"], "solid", 1.8)]
    for col, name, color, dash, width in lines:
        fig.add_trace(go.Scatter(x=pred.index, y=ml.swing_from_vol(pred[col]), name=name,
                                 line={"color": color, "dash": dash, "width": width},
                                 hovertemplate="±%{y:.1f} %"), row=2, col=1)
    # Shared style, legend below, units above each panel.
    charts.base_layout(fig, height=480)
    fig.update_layout(showlegend=True, legend={"orientation": "h", "y": -0.12, "x": 0})
    fig.update_layout(margin={"t": 34})  # room for the unit above the top panel
    fig.update_yaxes(tickformat=",", row=1, col=1)
    fig.update_yaxes(ticksuffix=" %", row=2, col=1)
    for yref, label in (("y domain", f"Cocoa price, {cur}/t"), ("y2 domain", "Swing over 20 trading days")):
        fig.add_annotation(xref="paper", yref=yref, x=0, y=1, xanchor="left", yanchor="bottom",
                           yshift=4, text=label, showarrow=False, font={"size": 11})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_history(r: dict, s: dict) -> None:
    """Walk-forward forecasts against what really happened, in the chosen period (R5-S9)."""
    ui.anchor("crt-model-history")
    with ui.section(txt.HIST_TITLE, txt.HIST_TEXT, "model-history"):
        # Forecast and price from the start of the chosen period.
        pred = r["pred"]
        start = pd.Timestamp(s["start"]) if s["start"] else pred.index[0]
        pred = pred[pred.index >= start]
        prices = queries.price(start=start.date(), currency=s["cur"])
        if pred.empty or prices.empty:
            ui.empty_state(txt.NO_MODEL)
            return
        charts.show(_history_figure(prices, pred, s["cur"]), key="model-history")
        ui.source_line(["yahoo_ccf"], txt.HIST_EXTRA.format(first=ml.FIRST_TEST_YEAR) +
                       " Model: own random forest.")
        ui.limit_note(txt.HIST_LIMIT)


# ---------- 4. Drivers ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _drivers_figure(imp: pd.Series) -> go.Figure:
    """Horizontal bars of the permutation importance in %, largest on top."""
    # Horizontal bars, most important input at the top.
    imp = imp.sort_values()
    names = [ml.FEATURES[k][0] for k in imp.index]
    fig = go.Figure(go.Bar(x=imp.to_numpy(), y=names, orientation="h", marker_color=C["main"],
                           text=[f"{v:.1f} %" for v in imp], textposition="outside",
                           hovertemplate="%{y}: %{x:.1f} %<extra></extra>", cliponaxis=False))
    charts.base_layout(fig, y_format="", height=30 * len(imp) + 60, hovermode="closest")
    fig.update_xaxes(ticksuffix=" %", range=[0, float(imp.max()) * 1.15])
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_drivers(r: dict) -> None:
    """Which inputs the forecast depends on, and how much of it is the price itself."""
    ui.anchor("crt-model-drivers")
    with ui.section(txt.DRIVERS_TITLE, txt.DRIVERS_TEXT, "model-drivers"):
        # Share of all price-based inputs, then the bar chart.
        imp = r["importance"]
        price_keys = [k for k, (_, src) in ml.FEATURES.items() if src == "yahoo_ccf"]
        top = float(imp[imp.index.isin(price_keys)].sum())
        st.html(f'<p class="crt-intro">{escape(txt.DRIVERS_SENTENCE.format(top=f"{top:.0f}", rest=f"{100 - top:.0f}"))}</p>')
        charts.show(_drivers_figure(imp), key="model-drivers")
        ui.source_line(["yahoo_ccf", "open_meteo", "noaa_roni", "cftc_cot", "fred_dexszus",
                        "nyfed_gscpi"], txt.DRIVERS_EXTRA)


# ---------- 5. Test ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _test_figure(m: pd.DataFrame) -> go.Figure:
    """Average error per method as bars, our forest highlighted."""
    # Random forest highlighted, the simple rules in the minor colour.
    order = list(ml.MODELS)[::-1]
    colors = [C["main"] if k == "rf" else C["minor"] for k in order]
    fig = go.Figure(go.Bar(x=m.loc[order, "mape"], y=[ml.MODELS[k] for k in order],
                           orientation="h", marker_color=colors,
                           text=[f"{v:.1f} %" for v in m.loc[order, "mape"]],
                           textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:.1f} %<extra></extra>"))
    charts.base_layout(fig, y_format="", height=220, hovermode="closest")
    fig.update_xaxes(ticksuffix=" %", range=[0, float(m["mape"].max()) * 1.2],
                     title_text="Average error in % of the actual swing (lower is better)")
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _win(m: pd.DataFrame, key: str) -> str:
    """Share of test days on which a method was closer than the 20-day rule."""
    return "–" if key == "naive20" else f"{m.loc[key, 'win_vs_naive20']:.0f} % of days"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_test(r: dict) -> None:
    """Model vs. simple rules on the test years: chart and table of the errors (R5-S3, R5-S5)."""
    ui.anchor("crt-model-test")
    with ui.section(txt.TEST_TITLE, txt.TEST_TEXT, "model-test"):
        # Summary sentence, bar chart and table of the error measures.
        m = r["metrics"]
        st.html(f'<p class="crt-intro">{escape(txt.TEST_SENTENCE.format(**ml.test_summary(m)))}</p>')
        charts.show(_test_figure(m), key="model-test")
        head = "".join(f'<th class="{"crt-table__num" if i else ""}">{escape(c)}</th>'
                       for i, c in enumerate(txt.TEST_COLS))
        rows = "".join(
            f'<tr><td>{"<b>" if k == "rf" else ""}{escape(name)}{"</b>" if k == "rf" else ""}</td>'
            f'<td class="crt-table__num">{m.loc[k, "mape"]:.1f} %</td>'
            f'<td class="crt-table__num">{m.loc[k, "mae_pp"]:.2f}</td>'
            f'<td class="crt-table__num">{_win(m, k)}</td></tr>'
            for k, name in ml.MODELS.items())
        st.html(f'<table class="crt-table"><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>')
        ui.source_line(["pedregosa_2011", "breiman_2001"],
                       txt.TEST_EXTRA.format(first=ml.FIRST_TEST_YEAR,
                                             days=fmt.fmt_int(len(r["pred"]))))
        ui.limit_note(txt.TEST_LIMIT)


# ---------- Foot ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_foot() -> None:
    """Closing note and all sources of the page."""
    ui.section_title(txt.FOOT_TITLE, txt.FOOT_TEXT)
    ui.source_line(txt.SOURCE_KEYS)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def main() -> None:
    """Build the page; training runs once and is then cached (queries.model_results)."""
    # Head and settings; without price data there is nothing to forecast.
    render_head()
    last_day = queries.last_price_date()
    if last_day is None:
        ui.empty_state(txt.NO_MODEL)
        return
    s = render_settings(last_day)
    # Train (or read from the cache) the model once for the whole page.
    with st.spinner(txt.TRAINING):
        r = queries.model_results()
    if not r:
        ui.empty_state(txt.NO_MODEL)
        return
    # Sections in page order.
    render_how(r)       # first: what the model is, before its answer (team decision 26.11.)
    render_today(r, s)
    render_history(r, s)
    render_drivers(r)
    render_test(r)
    render_details(r)   # technical fact sheet and retrain button
    render_foot()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
main()
