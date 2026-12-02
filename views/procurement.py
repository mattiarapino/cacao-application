"""Procurement page, built after mockup Procurement V1 and Technischer_Plan_Procurement.md.

Answers the buyer's question: what does a purchase cost me, how large is the risk
if I wait, and what have I already decided? Sections in page order: head with the
4 steps, settings (currency, quantity), key figures, 1 scenario, 2 price and franc,
3 strategy replay, 4 purchase decisions (form, chart, table with delete), foot.

Stories: R4-S4, R4-S5, R2-S4, R3-S6, R3-S7, R3-S8, R4-S7, R1-S2.
Data only through cocoa_risk/queries.py and db.add_purchase / db.delete_purchase,
calculations in cocoa_risk/procurement_logic.py, fixed texts in
cocoa_risk/content_procurement.py, layout pieces from cocoa_risk/ui.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_risk import charts, config, db, queries, state, ui
from cocoa_risk import content_model as mtxt
from cocoa_risk import content_procurement as txt
from cocoa_risk import formatting as fmt
from cocoa_risk import price_logic
from cocoa_risk import procurement_logic as pl

C = config.CHART_COLORS
P = config.PALETTE
PAGE = "procurement"
QTY_KEY = "crt_procurement_qty"
PICK_KEY = "crt_procurement_qty_pick"
CHANGE_KEY = "crt_procurement_change"
CHANGE_PENDING = "crt_procurement_change_pending"  # set by a heatmap click, applied before the slider
HORIZON_KEY = "crt_procurement_horizon"
MONTHS_KEY = "crt_procurement_months"
CELL_KEY = "crt_procurement_fx_cell"           # last heatmap cell that was applied
TABLE_KEY = "crt_procurement_table"
FORM_KEY = "crt_proc_form"
NBSP = " "


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _signed(value: float, decimals: int = 0) -> str:
    """+20 / −13 with a real minus sign; a value that rounds to zero has no sign."""
    text = f"{value:+,.{decimals}f}"
    return text[1:] if float(text.replace(",", "")) == 0 else text.replace("-", "−")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _money(value: float, cur: str, signed: bool = False) -> str:
    """"CHF 23.4 m", "+CHF 4.7 m", "USD 840 k" (below 1 million in thousands)."""
    sign = ("+" if value > 0 else "−" if value < 0 else "") if signed else ("−" if value < 0 else "")
    v = abs(value)
    body = f"{v / 1e6:,.1f} m" if v >= 1e6 or v == 0 else f"{v / 1e3:,.0f} k"
    return f"{sign}{cur} {body}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _money_range(lo: float, hi: float, cur: str) -> str:
    """"USD 42.9–72.8 m" when both ends are in millions, else two full amounts."""
    a, b = _money(lo, cur), _money(hi, cur)
    if a.endswith(" m") and b.endswith(" m") and lo >= 0:
        return f"{a[:-2]}–{b[len(cur) + 1:]}"
    return f"{a} – {b}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _plural(n: int, word: str) -> str:
    """"purchase" / "purchases" depending on n."""
    return word if n == 1 else word + "s"


# ---------- Cached helpers (simple parameters only) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _moves(days: int) -> pd.Series:
    """All historical price changes over `days` trading days, in % (basis of the ranges)."""
    return pl.historical_moves(queries.price()["close"], days)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _fx_moves() -> pd.Series:
    """Historical 3-month changes of USD/CHF in %, for the help line under the heatmap."""
    return pl.historical_moves(queries.fx_chf_per_usd(), pl.HORIZONS[3])


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _replay(months: int) -> tuple[dict, str, str]:
    """Strategy replay over all start months, plus the first and last month as text."""
    monthly = pl.monthly_means(queries.price())
    if monthly.empty:
        return {}, "", ""
    return (pl.strategy_replay(monthly, months), fmt.fmt_month(monthly.index[0]),
            fmt.fmt_month(monthly.index[-1]))


# ---------- 1. Head ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_head() -> None:
    """Kicker, title, one sentence and the row of 4 steps (R1)."""
    ui.page_head(txt.KICKER, txt.TITLE, txt.INTRO)
    ui.step_row(txt.STEPS)


# ---------- 2. Settings ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _qty_changed() -> None:
    """Typed quantity: highlight the matching quick pick, or none."""
    qty = st.session_state[QTY_KEY]
    st.session_state[PICK_KEY] = qty if qty in txt.QTY_PICKS else None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _pick_changed() -> None:
    """Quick pick clicked: copy it into the number field (clicking it again unselects it)."""
    if st.session_state[PICK_KEY] is not None:
        st.session_state[QTY_KEY] = st.session_state[PICK_KEY]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_settings() -> dict:
    """Currency (shared with other pages) and quantity with quick picks (same numbers as Home)."""
    # Defaults for quantity; currency is shared with the other pages.
    st.session_state.setdefault(QTY_KEY, txt.QTY_DEFAULT)
    st.session_state.setdefault(PICK_KEY, txt.QTY_DEFAULT)
    with ui.settings_bar(PAGE):
        cur = state.shared_segmented("currency", ["USD", "CHF"], PAGE, label="Currency",
                                     format_func=str)
        st.number_input(txt.QTY_LABEL, min_value=0, max_value=txt.QTY_MAX, step=1_000,
                        key=QTY_KEY, on_change=_qty_changed, width=180)
        st.segmented_control(txt.QTY_PICKS_LABEL, txt.QTY_PICKS, format_func=fmt.fmt_int,
                             key=PICK_KEY, on_change=_pick_changed)
    return {"cur": cur, "q": int(st.session_state[QTY_KEY] or 0)}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _market() -> dict | None:
    """Newest close (USD/t) and USD/CHF with their dates."""
    # Last close and the latest USD/CHF rate; no price data means no page.
    p = queries.price()
    if p.empty:
        return None
    fx = queries.fx_chf_per_usd()
    last = p.iloc[-1]
    return {"price": float(last["close"]), "price_day": last["date"].date(),
            "fx": float(fx.iloc[-1]) if not fx.empty else None,
            "fx_day": fx.index[-1].date() if not fx.empty else None}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _rate(m: dict, cur: str) -> float | None:
    """Conversion factor for the chosen currency (None: CHF without a rate)."""
    return 1.0 if cur == "USD" else m["fx"]


# ---------- 3. Key figures ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_kpis(s: dict, m: dict) -> None:
    """Four key figures: price, USD/CHF, cost of the quantity and its 90 % range in 3 months."""
    # Rate of the chosen currency; without it no CHF figures.
    cur, q = s["cur"], s["q"]
    rate = _rate(m, cur)
    if rate is None:
        ui.empty_state(txt.NO_FX)
        return
    # Price and its note in the chosen currency.
    price = m["price"] * rate
    note_price = f"CC=F, {fmt.fmt_day(m['price_day'])}"
    if cur == "CHF":
        note_price = f"{fmt.fmt_int(m['price'])} USD/t × {m['fx']:.4f}, {fmt.fmt_day(m['price_day'])}"
    # Typical 3-month move and the total cost of the quantity.
    moves = _moves(pl.HORIZONS[3])
    stats = pl.move_stats(moves, 0)
    total = pl.cost(q, m["price"], rate)
    # Four key figures in one row.
    metrics = [
        ui.Metric(txt.KPI_PRICE, f"{fmt.fmt_int(price)} {cur}/t", note_price),
        ui.Metric(txt.KPI_FX, f"{m['fx']:.4f}" if m["fx"] else "–",
                  f"CHF per USD, FRED, {fmt.fmt_day(m['fx_day'])}" if m["fx"] else "no data"),
        ui.Metric(txt.KPI_COST.format(q=fmt.fmt_int(q)), _money(total, cur),
                  "price × quantity" + (" × rate" if cur == "CHF" else "")),
        ui.Metric(txt.KPI_RANGE,
                  _money_range(total * (1 + stats['p5'] / 100), total * (1 + stats['p95'] / 100),
                               cur) if q and stats["n"] else "–",
                  txt.KPI_RANGE_NOTE),
    ]
    ui.metric_row(metrics, key="proc")


# ---------- Model hint (R5 output used for the purchase decision) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_model_hint(s: dict, m: dict) -> None:
    """Short box with the own model's forecast swing, applied to the chosen quantity."""
    # Only with a rate and a quantity: train (or read cached) the model.
    rate = _rate(m, s["cur"])
    if rate is None or not s["q"]:
        return
    with st.spinner(mtxt.TRAINING):
        r = queries.model_results()
    if not r:
        return
    with ui.section(mtxt.PROC_TITLE, mtxt.PROC_TEXT, "proc-model"):
        # Forecast swing applied to the cost of this quantity, with a link to the model page.
        total = pl.cost(s["q"], m["price"], rate)
        sw = r["swing"] / 100
        text = mtxt.PROC_SENTENCE.format(
            swing=f"{r['swing']:.1f} %", level=r["level"].lower(), q=fmt.fmt_int(s["q"]),
            lo=_money(total * (1 - sw), s["cur"]), hi=_money(total * (1 + sw), s["cur"]))
        st.html(f'<p class="crt-intro">{escape(text)} '
                f'{escape(mtxt.LEVEL_SENTENCE[r["level"]])}</p>')
        st.page_link("views/model.py", label=mtxt.PROC_LINK, icon=":material/arrow_forward:")
        ui.limit_note(mtxt.TODAY_LIMIT)


# ---------- 4. Step 1: scenario ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _scenario_figure(q: float, price: float, rate: float, cur: str, change: int,
                     hist: pd.DataFrame, stats: dict, h_label: str) -> go.Figure:
    """Top: cost as a function of the price change. Bottom: how often each change happened.

    Both panels share the x axis (change in %), so the slider value, the cost line and
    the historical frequency can be read on one vertical line. The shaded band is the
    middle 90 % of the past moves.
    """
    # Top panel: total cost as a line over price changes from -50 % to +50 %.
    fig = charts.two_panels(200, 170)
    base = pl.cost(q, price, rate) / 1e6
    xs = np.arange(-50, 51)
    fig.add_trace(go.Scatter(x=xs, y=base * (1 + xs / 100), mode="lines",
                             line={"color": P["vinho"], "width": 2},
                             hovertemplate=f"%{{x:+d}} %: {cur} %{{y:,.1f}} m<extra></extra>"),
                  row=1, col=1)
    fig.add_hline(y=base, line={"color": C["minor"], "dash": "dash", "width": 1}, row=1, col=1)
    # Today's cost as a point; the chosen change as an arrow to the new cost.
    after = base * (1 + change / 100)
    fig.add_trace(go.Scatter(x=[0], y=[base], mode="markers+text", text=["Today"],
                             textposition="bottom center", hoverinfo="skip",
                             marker={"symbol": "square", "size": 10, "color": P["white"],
                                     "line": {"color": P["vinho"], "width": 1.5}}), row=1, col=1)
    if change:
        fig.add_trace(go.Scatter(x=[change, change], y=[base, after], mode="lines",
                                 line={"color": P["vinho"], "width": 3}, hoverinfo="skip"),
                      row=1, col=1)
        fig.add_trace(go.Scatter(
            x=[change], y=[after], mode="markers+text", hoverinfo="skip",
            text=[f"<b>{_money((after - base) * 1e6, cur, signed=True)}</b>"],
            textposition="top center" if change > 0 else "bottom center",
            marker={"symbol": "square", "size": 11, "color": P["vinho"]}), row=1, col=1)
    # Bars at least as extreme as the chosen change (same direction) are highlighted.
    # Bottom panel: how often each change happened; the tail beyond the choice is dark.
    tail = [(c >= change if change > 0 else c <= change) if change else False
            for c in hist["center"]]
    fig.add_trace(go.Bar(x=hist["center"], y=hist["share"], width=4.4,
                         marker={"color": [P["vinho"] if t else C["minor"] for t in tail]},
                         customdata=hist["label"],
                         hovertemplate="%{customdata}: %{y:.1f} % of periods<extra></extra>"),
                  row=2, col=1)
    # Chosen change as a line, the 5-95 % range of past moves as a band.
    if change:
        fig.add_vline(x=change, line={"color": P["vinho"], "dash": "dash", "width": 1}, row=2, col=1)
    if stats["n"]:
        for row in (1, 2):
            fig.add_vrect(x0=max(stats["p5"], -55), x1=min(stats["p95"], 55),
                          fillcolor=P["areia"], opacity=0.7, line_width=0, layer="below",
                          row=row, col=1)
    # Shared style, axes in % and million, panel labels.
    charts.base_layout(fig, height=420, hovermode="closest")
    fig.update_xaxes(range=[-56, 56], tickvals=[-50, -25, 0, 25, 50],
                     ticktext=["≤ −50 %", "−25 %", "0 %", "+25 %", "≥ +50 %"], row=2, col=1)
    fig.update_xaxes(range=[-56, 56], showticklabels=False, row=1, col=1)
    fig.update_yaxes(tickformat=",.1f", ticksuffix=" m", row=1, col=1)
    fig.update_yaxes(ticksuffix=" %", tickformat=".0f", row=2, col=1)
    fig.update_layout(bargap=0.05, margin=dict(charts.MARGIN, l=72, t=28))
    fig.add_annotation(xref="paper", yref="paper", x=0, y=1, yshift=8, xanchor="left",
                       yanchor="bottom", showarrow=False, text=f"<b>{txt.SC_TOP}</b> · {cur} m",
                       font={"size": 11})
    fig.add_annotation(xref="paper", yref="y2 domain", x=0, y=1, yshift=6, xanchor="left",
                       yanchor="bottom", showarrow=False,
                       text=f"<b>{escape(txt.SC_BOTTOM.format(h=h_label))}</b>", font={"size": 11})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_scenario(s: dict, m: dict) -> None:
    """Step 1: what if the price rises or falls by x %, and how often did that happen (R4-S4).

    Called inside the fragment render_scenario_and_fx, so it has its own error guard.
    """
    try:
        ui.anchor("crt-proc-scenario")
        with ui.section(txt.SC_TITLE, txt.SC_TEXT, "proc-scenario"):
            # A widget's value cannot be changed after it was drawn in this run, so a
            # heatmap click is parked in CHANGE_PENDING and applied here, before the slider.
            if CHANGE_PENDING in st.session_state:
                st.session_state[CHANGE_KEY] = st.session_state.pop(CHANGE_PENDING)
            st.session_state.setdefault(CHANGE_KEY, 20)
            st.session_state.setdefault(HORIZON_KEY, 3)
            with st.container(horizontal=True, gap="large", vertical_alignment="bottom"):
                change = st.slider(txt.SC_SLIDER, -50, 50, step=1, format="%+d %%",
                                   key=CHANGE_KEY, width=320)
                months = st.segmented_control(txt.SC_HORIZON, list(txt.HORIZON_LABELS),
                                              format_func=txt.HORIZON_LABELS.get,
                                              key=HORIZON_KEY, required=True) or 3
            # Without a rate or a quantity there is nothing to calculate.
            cur, q = s["cur"], s["q"]
            rate = _rate(m, cur)
            if rate is None:
                ui.empty_state(txt.NO_FX)
                return
            if q == 0:
                ui.empty_state(txt.ZERO_QUANTITY)
                return
            # Cost after the change and the sentence above the chart.
            sc = pl.scenario(q, m["price"], rate, change)
            verb = "rises" if change >= 0 else "falls"
            st.html(
                '<div class="crt-scn">'
                f'<div class="crt-scn__cell"><span>{txt.SC_TODAY}</span><b>{_money(sc["today"], cur)}</b></div>'
                f'<div class="crt-scn__cell"><span>{escape(txt.SC_IF.format(verb=verb, x=abs(change)))}'
                f'</span><b>{_money(sc["scenario"], cur)}</b></div>'
                f'<div class="crt-scn__cell crt-scn__cell--dark"><span>{txt.SC_DIFF}</span>'
                f'<b>{_money(sc["diff"], cur, signed=True)}</b></div></div>')
            # Past moves of the chosen horizon, then the chart.
            moves = _moves(pl.HORIZONS[months])
            stats = pl.move_stats(moves, change)
            h_label = txt.HORIZON_LABELS[months]
            charts.show(_scenario_figure(q, m["price"], rate, cur, change, pl.histogram(moves),
                                         stats, h_label), "crt-proc-chart-scenario")
            st.html(f'<p class="crt-source">{escape(txt.SC_LEGEND)}</p>')
            # Sentence: how often such a move happened, or the usual range if the change is 0.
            step = _money(pl.cost(q, m["price"], rate) * 0.1, cur)
            if change and stats["share"] is not None:
                sentence = txt.SC_SENTENCE.format(
                    verb="rose" if change > 0 else "fell", x=abs(change), h=h_label,
                    share=f"{stats['share']:.0f}{NBSP}%", word=txt.SC_WORDS[stats["word"]],
                    step=step)
            else:
                sentence = txt.SC_ZERO.format(h=h_label, p5=_signed(stats["p5"]),
                                              p95=_signed(stats["p95"]), step=step)
            st.html(f'<p class="crt-explain">{escape(sentence)}</p>')
            ui.source_line(["yahoo_ccf", "fred_dexszus"] if cur == "CHF" else ["yahoo_ccf"],
                           txt.SC_EXTRA)
            ui.limit_note(txt.SC_LIMIT)
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# ---------- 5. Step 2: price and franc ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _fx_figure(grid: pd.DataFrame, selected: tuple[int, int] | None) -> go.Figure:
    """Cost in CHF m for price change x USD/CHF change; colour = difference to today."""
    base = grid.loc[0, 0]
    rel = (grid / base - 1) * 100
    xs = [f"{_signed(p)} %" if p else "±0 %" for p in grid.columns]
    ys = [f"{_signed(f)} %" if f else "±0 %" for f in grid.index]
    fig = go.Figure(go.Heatmap(
        z=rel.to_numpy(), x=xs, y=ys, zmin=-55, zmax=55, showscale=False,
        colorscale=[[0, P["verde"]], [0.5, P["white"]], [1, P["vinho"]]],
        text=[[f"{v:,.1f}" for v in row] for row in grid.to_numpy()],
        texttemplate="%{text}", textfont={"size": 11},
        hoverinfo="skip", xgap=2, ygap=2))
    # Streamlit reports clicks on markers, not on heatmap cells: one invisible square
    # marker per cell carries the click and the hover.
    cells = [(x, y, p, f, v) for y, f, row in zip(ys, grid.index, grid.to_numpy())
             for x, p, v in zip(xs, grid.columns, row)]
    fig.add_trace(go.Scatter(
        x=[c[0] for c in cells], y=[c[1] for c in cells], mode="markers",
        customdata=[[c[2], c[3]] for c in cells], text=[f"{c[4]:,.1f}" for c in cells],
        marker={"symbol": "square", "size": 34, "color": "rgba(0,0,0,0)"},
        hovertemplate="Price %{x}, USD/CHF %{y}: CHF %{text} m<extra></extra>",
        showlegend=False))
    if selected:
        p, f = selected
        fig.add_shape(type="rect", x0=list(grid.columns).index(p) - 0.5,
                      x1=list(grid.columns).index(p) + 0.5,
                      y0=list(grid.index).index(f) - 0.5, y1=list(grid.index).index(f) + 0.5,
                      line={"color": P["vinho"], "width": 2.5})
    charts.base_layout(fig, height=5 * 40 + 70, hovermode="closest")
    fig.update_xaxes(title={"text": txt.FX_X, "font": {"size": 12}}, showgrid=False,
                     type="category", range=[-0.5, len(xs) - 0.5])
    fig.update_yaxes(title={"text": txt.FX_Y, "font": {"size": 12}}, showgrid=False,
                     type="category", range=[len(ys) - 0.5, -0.5])
    fig.update_layout(margin=dict(charts.MARGIN, l=80, b=56), dragmode=False)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_fx(s: dict, m: dict) -> None:
    """Step 2: price and franc together; a click on a cell sets the slider of step 1 (R4-S4)."""
    try:
        ui.anchor("crt-proc-currency")
        with ui.section(txt.FX_TITLE, txt.FX_TEXT, "proc-fx"):
            # Without a rate or a quantity there is nothing to show.
            q = s["q"]
            if m["fx"] is None:
                ui.empty_state(txt.NO_FX)
                return
            if q == 0:
                ui.empty_state(txt.ZERO_QUANTITY)
                return
            # Cost grid (price change x exchange rate change); the slider value is preselected.
            grid = pl.fx_grid(q, m["price"], m["fx"])
            change = int(st.session_state.get(CHANGE_KEY, 20))
            selected = st.session_state.get(CELL_KEY)
            if selected is None or selected[0] != change:
                selected = (change, 0) if change in grid.columns else None
            # Grid chart; a click on a cell sets the slider of the scenario above.
            event = st.plotly_chart(_fx_figure(grid, selected), width="stretch",
                                    key="crt-proc-chart-fx", config=charts.CHART_CONFIG,
                                    theme=None, on_select="rerun", selection_mode="points")
            points = event.selection.points if event else []
            if points:
                cell = points[0].get("customdata") or [None, None]
                cell = (int(cell[0]), int(cell[1])) if cell[0] is not None else None
                if cell and cell != st.session_state.get(CELL_KEY):
                    st.session_state[CELL_KEY] = cell
                    st.session_state[CHANGE_PENDING] = cell[0]
                    st.session_state["crt_proc_fx_toast"] = txt.FX_TOAST.format(p=_signed(cell[0]))
                    st.rerun(scope="fragment")  # the scenario above follows
            # Sentence for the selected cell, then the usual range of the exchange rate.
            if selected:
                p, f = selected
                st.html(f'<p class="crt-explain">{escape(txt.FX_SENTENCE.format(q=fmt.fmt_int(q), p=_signed(p), f=_signed(f), v=_money(grid.loc[f, p] * 1e6, "CHF")))} '
                        f'{escape(txt.FX_FACT)}</p>')
            fxm = _fx_moves()
            help_line = txt.FX_HELP.format(lo=_signed(fxm.quantile(0.05), 1),
                                           hi=_signed(fxm.quantile(0.95), 1)) if len(fxm) else ""
            ui.source_line(["yahoo_ccf", "fred_dexszus"], f"{txt.FX_EXTRA} {help_line}")
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_scenario_and_fx(s: dict, m: dict) -> None:
    """Scenario and heatmap rerun together: the slider and the selected cell stay in step."""
    render_scenario(s, m)
    render_fx(s, m)
    toast = st.session_state.pop("crt_proc_fx_toast", None)
    if toast:  # shown after the rerun, so it is not lost
        st.toast(toast, icon=":material/check:")


# ---------- 6. Step 3: strategy replay ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _strategy_figure(r: dict, months: int) -> go.Figure:
    """Range plot per strategy: 90 % whisker, middle 50 % box, median square, worst case diamond."""
    # Row names and x range with room for the worst-case labels.
    names = [txt.ST_ROWS[k][0].format(m=months) for k in pl.STRATEGIES]
    lo = min(r[k]["p5"] for k in pl.STRATEGIES)
    hi = max(r[k]["p95"] for k in pl.STRATEGIES)
    x_max = hi + max(8.0, (hi - lo) * 0.25)
    x_min = lo - 5
    fig = go.Figure()
    # Per strategy: 5-95 % range, 25-75 % range, median and worst case.
    for i, k in enumerate(pl.STRATEGIES):
        v = r[k]
        fig.add_trace(go.Scatter(x=[v["p5"], v["p95"]], y=[i, i], mode="lines",
                                 line={"color": C["minor"], "width": 2}, hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=[v["p25"], v["p75"]], y=[i, i], mode="lines",
                                 line={"color": P["vinho"], "width": 12}, hoverinfo="skip"))
        fig.add_trace(go.Scatter(
            x=[v["median"]], y=[i], mode="markers",
            marker={"symbol": "square", "size": 8, "color": P["white"],
                    "line": {"color": P["vinho"], "width": 1.5}},
            hovertemplate=(f"{names[i]}<br>median {_signed(v['median'], 1)} %, middle 50 %: "
                           f"{_signed(v['p25'], 1)} to {_signed(v['p75'], 1)} %, 90 %: "
                           f"{_signed(v['p5'], 1)} to {_signed(v['p95'], 1)} %<extra></extra>")))
        if k != "today":
            worst = v["worst"]
            # An extreme worst case would squash the boxes; it is pinned to the edge with an arrow.
            inside = worst <= x_max
            fig.add_trace(go.Scatter(
                x=[worst if inside else x_max], y=[i], mode="markers+text" if not inside else "markers",
                text=[f"{_signed(worst)} % →"], textposition="top center",
                textfont={"size": 10, "color": P["verde"]},
                marker={"symbol": "diamond", "size": 10, "color": P["verde"]},
                hovertemplate=f"Worst start month since 2000: {_signed(worst, 1)} %<extra></extra>"))
    # Zero line and shared style.
    fig.add_vline(x=0, line={"color": C["minor"], "dash": "dot", "width": 1})
    charts.base_layout(fig, height=3 * 64 + 60, hovermode="closest")
    fig.update_yaxes(tickvals=[0, 1, 2], ticktext=[f"<b>{n}</b>" for n in names],
                     autorange="reversed", showgrid=False, fixedrange=True, range=[2.5, -0.5])
    fig.update_xaxes(range=[x_min, x_max + 2], ticksuffix=" %", zeroline=False, fixedrange=True)
    fig.update_layout(margin=dict(charts.MARGIN, l=190, t=16), dragmode=False)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_strategy(s: dict, m: dict) -> None:
    """Step 3: buy today, wait, or spread over m months, replayed on every start month since 2000."""
    try:
        ui.anchor("crt-proc-strategy")
        with ui.section(txt.ST_TITLE, txt.ST_TEXT, "proc-strategy"):
            # Months to spread over (3, 6, 12) and the replay of all past starts.
            st.session_state.setdefault(MONTHS_KEY, 6)
            months = st.segmented_control(txt.ST_MONTHS, [3, 6, 12], key=MONTHS_KEY,
                                          required=True) or 6
            r, first, last = _replay(months)
            if not r or r["spread"]["n"] == 0:
                ui.empty_state(txt.NO_DATA)
                return
            # Chart, legend and one summary row per strategy.
            charts.show(_strategy_figure(r, months), "crt-proc-chart-strategy")
            st.html(f'<p class="crt-source">{escape(txt.ST_LEGEND)}</p>')
            cur, q = s["cur"], s["q"]
            rate = _rate(m, cur)
            rows = []
            for k in pl.STRATEGIES:
                v = r[k]
                title, sub = txt.ST_ROWS[k]
                if k == "today":
                    span, worst = "±0 %", "known today"
                else:
                    span = f"{_signed(v['p5'])} to {_signed(v['p95'])} %"
                    worst = (f"worst 5 %: {_money(pl.cost(q, m['price'], rate) * v['p95'] / 100, cur, True)}"
                             if q and rate else "")
                rows.append(f'<div><b>{escape(title.format(m=months))}</b><small>'
                            f'{escape(sub.format(m=months))}</small><span>{escape(span)}</span>'
                            f'<small>{escape(worst)}</small></div>')
            st.html(f'<div class="crt-strat">{"".join(rows)}</div>')
            # Sentence in money for this quantity; note if spreading halves the worst case.
            if q and rate:
                total = pl.cost(q, m["price"], rate)
                sentence = txt.ST_SENTENCE.format(
                    m=months, wait=f"{_signed(r['wait']['p95'])}{NBSP}%",
                    spread=f"{_signed(r['spread']['p95'])}{NBSP}%", q=fmt.fmt_int(q),
                    wait_cost=_money(total * r["wait"]["p95"] / 100, cur),
                    spread_cost=_money(total * r["spread"]["p95"] / 100, cur))
                # Only said when it holds: spreading not cheaper in the median, and its
                # worst 5 % about half of waiting's.
                ratio = r["spread"]["p95"] / r["wait"]["p95"] if r["wait"]["p95"] > 0 else 0
                if r["spread"]["median"] >= 0 and 0.35 <= ratio <= 0.65:
                    sentence += txt.ST_HALF
                st.html(f'<p class="crt-explain">{escape(sentence)}</p>')
            else:
                ui.empty_state(txt.ZERO_QUANTITY if not q else txt.NO_FX)
            ui.source_line(["yahoo_ccf"], txt.ST_EXTRA.format(first=first, last=last))
            ui.limit_note(txt.ST_LIMIT)
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# ---------- 7. Step 4: purchase decisions ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _save(m: dict) -> None:
    """Form handler: check, fill in the close if no price was given, save, report."""
    # Values from the form fields, checked together.
    day = st.session_state.get("crt_proc_f_date")
    qty = st.session_state.get("crt_proc_f_qty")
    price = st.session_state.get("crt_proc_f_price")
    note = (st.session_state.get("crt_proc_f_note") or "").strip()
    errors = pl.validate_purchase(day, qty, price, note, date.today())
    # No price given: take the close of that day from the database.
    used_close = None
    if not errors and price is None:
        found = queries.close_on(day)
        if found is None:
            errors.append(txt.NO_CLOSE)
        else:
            used_close, price = found
    if errors:
        st.session_state["crt_proc_errors"] = errors
        return
    # Save, then prepare the toast with what was stored.
    db.add_purchase(day.isoformat(), float(qty), float(price), note)
    msg = txt.SAVED.format(q=fmt.fmt_int(qty), p=fmt.fmt_int(price), day=fmt.fmt_day(day))
    if used_close:
        msg += txt.SAVED_CLOSE.format(day=fmt.fmt_day(used_close))
    st.session_state["crt_proc_saved"] = msg
    st.session_state.pop("crt_proc_errors", None)
    # Empty the fields for the next entry (the date stays).
    st.session_state["crt_proc_f_qty"] = None
    st.session_state["crt_proc_f_price"] = None
    st.session_state["crt_proc_f_note"] = ""


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_form(m: dict) -> None:
    """Form for a new purchase; st.form sends all fields at once, so typing causes no reruns."""
    # Form in one row: date, quantity, price, note, save.
    default_day = m["price_day"]
    with st.form(FORM_KEY, clear_on_submit=False, border=False):
        with st.container(horizontal=True, gap="small", vertical_alignment="bottom",
                          key="crt-proc-form-row"):
            st.date_input(txt.F_DATE, value=default_day, min_value=pl.FIRST_DATE,
                          max_value=date.today(), key="crt_proc_f_date", format="DD.MM.YYYY",
                          width=150)
            st.number_input(txt.F_QTY, min_value=0.0, step=100.0, value=None, format="%.0f",
                            placeholder="e.g. 1,000", key="crt_proc_f_qty", width=140)
            st.number_input(txt.F_PRICE, min_value=0.0, step=10.0, value=None, format="%.0f",
                            placeholder="close of that day", key="crt_proc_f_price", width=160)
            st.text_input(txt.F_NOTE, max_chars=pl.NOTE_MAX, placeholder=txt.F_NOTE_PH,
                          key="crt_proc_f_note")
            st.form_submit_button(txt.F_SAVE, type="primary", on_click=_save, args=(m,))
        st.html(f'<p class="crt-source">{escape(txt.F_HELP.format(day=fmt.fmt_day(default_day), close=fmt.fmt_int(m["price"])))}</p>')
    # Errors and the toast of the last save.
    for e in st.session_state.pop("crt_proc_errors", []):
        st.error(e, icon=":material/error:")
    saved = st.session_state.pop("crt_proc_saved", None)
    if saved:
        st.toast(saved, icon=":material/check:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _buys_figure(prices: pd.DataFrame, summary: dict | None, highlight: list, cur: str,
                 first_buy: pd.Timestamp | None) -> go.Figure:
    """Price line with the saved purchases as diamonds (size by quantity) and their average.

    Shows at least the last year, or from 3 months before the first purchase.
    """
    # Price of the last year (or since the first purchase), with today's close labelled.
    end = prices["date"].max()
    start = min(end - pd.DateOffset(years=1),
                (first_buy - pd.DateOffset(months=3)) if first_buy is not None else end)
    line = prices[prices["date"] >= start]
    fig = go.Figure(go.Scatter(x=line["date"], y=line["close"], mode="lines",
                               line={"color": P["vinho"], "width": 1.6}, name="Cocoa price",
                               hovertemplate="%{x|%d %b %Y} · %{y:,.0f} USD/t<extra></extra>"))
    last = line.iloc[-1]
    fig.add_trace(go.Scatter(x=[last["date"]], y=[last["close"]], mode="markers+text",
                             text=[f"Today {fmt.fmt_int(last['close'])}"],
                             textposition="top left", hoverinfo="skip",
                             marker={"color": P["vinho"], "size": 7}))
    # Purchases as points sized by quantity, plus their average price as a line.
    if summary is not None:
        rows = summary["rows"]
        qmax = rows["quantity_t"].max()
        sizes = [9 if v < qmax / 3 else 12 if v < qmax * 2 / 3 else 15 for v in rows["quantity_t"]]
        fig.add_trace(go.Scatter(
            x=rows["date"], y=rows["price"], mode="markers", name="My purchase",
            marker={"symbol": "diamond", "size": sizes, "color": C["second"],
                    "line": {"color": [P["vinho"] if h else P["white"] for h in rows["hl"]],
                             "width": [3 if h else 1 for h in rows["hl"]]}},
            text=[f"{fmt.fmt_day(d)} · {fmt.fmt_int(q)} t at {fmt.fmt_int(v)} {cur}/t"
                  + (f" · {escape(n)}" if n else "")
                  for d, q, v, n in zip(rows["date"].dt.date, rows["quantity_t"], rows["price"],
                                        rows["note"])],
            hovertemplate="%{text}<extra></extra>"))
        fig.add_hline(y=summary["average"], line={"color": C["second"], "width": 1.2,
                                                  "dash": "dash"})
        fig.add_annotation(xref="paper", x=0.01, xanchor="left", y=summary["average"],
                           yanchor="bottom", showarrow=False, bgcolor=P["white"],
                           text=f"{txt.CHART_AVG} {fmt.fmt_int(summary['average'])}",
                           font={"color": C["second"], "size": 11})
    # Shared style.
    charts.base_layout(fig, y_title=f"{cur}/t", height=320, hovermode="closest")
    fig.update_yaxes(rangemode="tozero")
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _confirm_delete(ids: list[int]) -> None:
    """Ask before deleting the selected purchases (modal dialog)."""
    @st.dialog("Delete purchases")
    def dialog() -> None:
        """Body of the dialog; defined inside so it can use ids."""
        # Ask once; on "Delete" remove all selected purchases and refresh.
        n = len(ids)
        st.write(txt.DELETE_ASK.format(n=n, purchases=_plural(n, "purchase")))
        with st.container(horizontal=True):
            if st.button("Delete", type="primary", key="crt_proc_del_yes"):
                for pid in ids:
                    db.delete_purchase(int(pid))
                st.session_state.pop(TABLE_KEY, None)
                st.toast(txt.DELETED.format(n=n, purchases=_plural(n, "purchase")))
                st.rerun()
            if st.button("Cancel", key="crt_proc_del_no"):
                st.rerun()
    dialog()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_record(s: dict, m: dict) -> None:
    """Step 4: record, show and delete own purchase decisions, stored in SQLite (R4-S5, R2-S4)."""
    # Entry form first.
    ui.anchor("crt-proc-record")
    with ui.section(txt.REC_TITLE, txt.REC_TEXT, "proc-record"):
        with st.container(key="crt-proc-form"):
            render_form(m)
        cur = s["cur"]
        rate = _rate(m, cur)
        if rate is None:
            ui.empty_state(txt.NO_FX)
            return
        # Purchases with cost and difference to today, in the chosen currency.
        buys = queries.purchases()  # not cached: a saved decision shows at once
        fx = queries.fx_chf_per_usd()
        table = pl.purchase_table(buys, fx, m["price"], m["fx"] or np.nan, cur)
        picked = st.session_state.get(TABLE_KEY)
        rows_sel = list(picked["selection"]["rows"]) if picked else []
        prices = queries.price(currency=cur)
        # No purchases yet: only the price chart.
        if buys.empty:
            st.html(f'<p class="crt-explain">{escape(txt.NONE_YET)}</p>')
            charts.show(_buys_figure(prices, None, [], cur, None), "crt-proc-chart-buys")
            ui.source_line(["yahoo_ccf"])
            return
        # Summary sentence, chart with the purchases (selected ones highlighted).
        totals = pl.purchase_totals(table)
        diff = totals["paid_vs_today"]
        st.html('<p class="crt-explain">' + escape(txt.SUMMARY.format(
            n=totals["count"], purchases=_plural(totals["count"], "purchase"),
            t=fmt.fmt_int(totals["tonnes"]), avg=fmt.fmt_int(totals["average_usd"]),
            diff=_money(abs(diff), cur), direction="less" if diff >= 0 else "more")) + "</p>")
        summary = price_logic.purchase_summary(buys, fx, float(prices.iloc[-1]["close"]), cur,
                                               None, prices["date"].max().date())
        sel_ids = [int(table["id"].iloc[i]) for i in rows_sel if i < len(table)]
        if summary is not None:
            summary["rows"]["hl"] = summary["rows"]["id"].isin(sel_ids)
            summary["rows"]["note"] = summary["rows"]["note"].fillna("")
        first = pd.to_datetime(buys["purchase_date"]).min()
        charts.show(_buys_figure(prices, summary, rows_sel, cur, first), "crt-proc-chart-buys")
        # Table with the market situation of each purchase day.
        context = pl.market_context(table["date"], queries.price(), queries.weather("CIV", "rain"),
                                    queries.enso())
        view = pd.DataFrame({
            "Date": table["date"].dt.date, "Quantity (t)": table["quantity_t"],
            "Price paid (USD/t)": table["price_usd_t"], f"Cost ({cur})": table["cost"],
            f"Paid vs. today ({cur})": table["paid_vs_today"], "Market that day": context,
            "Note": table["note"]})
        st.dataframe(
            view, hide_index=True, width="stretch", key=TABLE_KEY, on_select="rerun",
            selection_mode="multi-row",
            column_config={
                "Date": st.column_config.DateColumn(format="D MMM YYYY"),
                "Quantity (t)": st.column_config.NumberColumn(format="%,.0f"),
                "Price paid (USD/t)": st.column_config.NumberColumn(format="%,.0f"),
                f"Cost ({cur})": st.column_config.NumberColumn(format="%,.0f"),
                f"Paid vs. today ({cur})": st.column_config.NumberColumn(format="%+,.0f"),
                "Market that day": st.column_config.TextColumn(width="large"),
                "Note": st.column_config.TextColumn(width="medium"),
            })
        # Total, delete button for the selected rows and sources.
        st.html(f'<p class="crt-total">{escape(txt.TOTAL.format(
            t=fmt.fmt_int(totals["tonnes"]), avg=fmt.fmt_int(totals["average_usd"]),
            cost=_money(totals["cost"], cur), diff=_money(diff, cur, signed=True)))}</p>')
        if st.button(txt.DELETE.format(n=len(sel_ids)), disabled=not sel_ids,
                     key="crt_proc_delete", icon=":material/delete:"):
            _confirm_delete(sel_ids)
        st.html(f'<p class="crt-source">{escape(txt.TABLE_NOTE)}</p>')
        ui.source_line(["yahoo_ccf", "fred_dexszus", "open_meteo", "noaa_roni"])


# ---------- 8. Foot ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_foot() -> None:
    """Limit of the page and a link to the Data page (R1-S2)."""
    ui.limit_note(txt.FOOT_LIMIT)
    st.page_link(txt.DATA_PAGE, label=txt.DATA_LINK, icon=":material/arrow_forward:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def main() -> None:
    """Build the page in mockup order."""
    # Head; without price data the page stops here.
    render_head()
    m = _market()
    if m is None:
        ui.empty_state(txt.NO_DATA)
        return
    # Settings, then the sections in page order.
    s = render_settings()
    render_kpis(s, m)
    render_model_hint(s, m)
    render_scenario_and_fx(s, m)
    render_strategy(s, m)
    render_record(s, m)
    render_foot()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
main()
