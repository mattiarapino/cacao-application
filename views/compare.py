"""Compare page, built after mockup Compare V5 and Technischer_Plan_Compare.md.

Answers the buyer's question: does anything move with cocoa that helps with the
timing of a purchase? Sections in page order: head, settings, chart 3 with the
choice of up to 3 series, episodes, correlation with cocoa, detail for one series,
good to know.

Stories: R3-S9, R2-S8, R3-S6, R3-S8, R4-S1, R4-S6, R4-S7, R1-S2.
Data only through cocoa_risk/queries.py, calculations in cocoa_risk/compare_logic.py,
fixed texts in cocoa_risk/content_compare.py, layout pieces from cocoa_risk/ui.py.
The three extra line colours (config.COMPARE_COLORS) are used on this page only.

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
from cocoa_risk import compare_logic as cl
from cocoa_risk import content_compare as txt
from cocoa_risk import formatting as fmt

C = config.CHART_COLORS
P = config.PALETTE
PAGE = "compare"
CZ = config.COMPARE_CROSSES_ZERO
INFO = txt.SERIES
# Own settings of this page (the period is shared, see state.py).
MODE_KEY = "crt_compare_mode"
SERIES_KEY = "crt_compare_series"
SLOTS_KEY = "crt_compare_slots"
WARN_KEY = "crt_compare_warn"
EPISODE_KEY = "crt_compare_episode"
BASIS_KEY = "crt_compare_basis"
DETAIL_KEY = "crt_compare_detail"
DETAIL_CLICK_KEY = "crt_compare_detail_click"  # last click in the list that was applied
LAG_KEY = "crt_compare_lag"
DASH_SVG = {"solid": "", "dash": "6 4", "dot": "1.5 3.5"}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _signed(value: float, decimals: int = 0) -> str:
    """+21 / −0.38 with a real minus sign; a value that rounds to zero has no sign."""
    text = f"{value:+,.{decimals}f}"
    if float(text.replace(",", "")) == 0:
        return text[1:]
    return text.replace("-", "−")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _label(sid: str) -> str:
    """Column name with unit, e.g. "Coffee (Arabica) [US cents/lb]"."""
    return f"{INFO[sid]['name']} [{INFO[sid]['unit']}]"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _style(sid: str, slots: dict[str, int]) -> tuple[str, str, float]:
    """Colour, dash and width of a line: cocoa Vinho, the others by their place."""
    if sid == cl.COCOA:
        return P["vinho"], "solid", 2.6
    place = slots.get(sid, 0)
    return config.COMPARE_COLORS[place], config.COMPARE_DASHES[place], 1.8


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _swatch(color: str, dash: str) -> str:
    """Small line sample (inline SVG) in the colour and dash of a series."""
    return (f'<svg class="crt-lineswatch" width="22" height="8" aria-hidden="true">'
            f'<line x1="0" y1="4" x2="22" y2="4" stroke="{color}" stroke-width="2.4" '
            f'stroke-dasharray="{DASH_SVG[dash]}"/></svg>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _refs(ids) -> list[str]:
    """Reference keys of the series, cocoa first, without repeats (same short citation once)."""
    keys, shorts = [], set()
    for sid in [cl.COCOA, *ids]:
        for k in INFO[sid]["refs"]:
            if references.short(k) not in shorts:
                shorts.add(references.short(k))
                keys.append(k)
    return keys


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _period_text(code: str) -> str:
    """"the last 5 years" / "all years since 2000"."""
    return {"1Y": "the last year", "5Y": "the last 5 years", "10Y": "the last 10 years",
            "ALL": "all years since 2000"}[code]


# ---------- Cached helpers (simple parameters only) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _changes() -> pd.DataFrame:
    """Monthly changes of all series, whole history."""
    return cl.changes(queries.compare_monthly(), CZ)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _corr(start: date | None, end: date, basis: str) -> pd.DataFrame:
    """Correlation of every series with cocoa in the period (one row per series)."""
    return cl.correlations_with_cocoa(queries.compare_monthly(), start, end, basis, CZ)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _pair(start: date | None, end: date):
    """Strongest pair among the other series, or None (used as a cross-check in the result box)."""
    return cl.strongest_pair(queries.compare_monthly(), start, end, CZ)


# ---------- 1. Head ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_head() -> None:
    """Kicker, title and one sentence (R1, R3-S8)."""
    ui.page_head(txt.KICKER, txt.TITLE, txt.INTRO)


# ---------- 2. Settings ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _init_state() -> None:
    """Choice of series and their places; kept when the page is left (no widget key)."""
    if SERIES_KEY not in st.session_state:
        st.session_state[SERIES_KEY] = list(txt.DEFAULT_SERIES)
        st.session_state[SLOTS_KEY] = {s: i for i, s in enumerate(txt.DEFAULT_SERIES)}
    st.session_state.setdefault(WARN_KEY, False)
    st.session_state.setdefault(MODE_KEY, "index")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_settings(last_day: date) -> dict:
    """Settings bar: period (shared with other pages), display, CSV of the view."""
    _init_state()
    with ui.settings_bar(PAGE):
        period = state.shared_segmented("period", txt.PERIODS, PAGE, label="Period",
                                        default=txt.DEFAULT_PERIOD)
        mode = st.segmented_control("Display", list(txt.MODES), key=MODE_KEY,
                                    format_func=txt.MODES.get, required=True) or "index"
        start, end = state.period_range(period, last_day)
        ids = tuple(st.session_state[SERIES_KEY])
        wide = queries.compare_daily(ids, start, end)
        shown = cl.index_to_100(wide, CZ) if mode == "index" else wide
        base = fmt.fmt_day(wide.index[0].date()) + " = 100" if not wide.empty else ""
        indexed = [s for s in wide.columns if s not in CZ] if mode == "index" else []
        table = cl.export_table(shown, list(wide.columns), {s: _label(s) for s in wide.columns},
                                indexed, base)
        # Own label + same height as the other controls, so the button lines up with them.
        with st.container(key="crt-compare-export", gap=None):
            st.html(f'<p class="crt-setlabel">{escape(txt.DOWNLOAD_LABEL)}</p>')
            st.download_button(txt.DOWNLOAD, table.to_csv(index=False).encode("utf-8"),
                               file_name=f"cocoa_compare_{end.isoformat()}.csv", mime="text/csv",
                               icon=":material/download:", key="crt-compare-csv",
                               on_click="ignore")
    return {"period": period, "mode": mode, "start": start, "end": end, "wide": wide,
            "shown": shown, "base": base, "ids": list(ids)}


# ---------- 3. Chart 3 with the choice of series ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _on_pick(category: str) -> None:
    """A pick button was clicked in one category: add or remove, at most 3 (compare_logic)."""
    sel = st.session_state.get(f"crt_compare_pick_{category}_w") or []
    chosen, slots, warn = cl.apply_pick(st.session_state[SERIES_KEY], st.session_state[SLOTS_KEY],
                                        sel, config.COMPARE_CATEGORIES[category])
    st.session_state[SERIES_KEY], st.session_state[SLOTS_KEY] = chosen, slots
    st.session_state[WARN_KEY] = warn


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _on_remove(sid: str) -> None:
    """× on a place: drop the series; the others keep their colour."""
    chosen, slots = cl.remove(st.session_state[SERIES_KEY], st.session_state[SLOTS_KEY], sid)
    st.session_state[SERIES_KEY], st.session_state[SLOTS_KEY] = chosen, slots
    st.session_state[WARN_KEY] = False


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _on_clear() -> None:
    """"Clear all": only cocoa is left."""
    st.session_state[SERIES_KEY], st.session_state[SLOTS_KEY] = [], {}
    st.session_state[WARN_KEY] = False


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _pick_label(sid: str) -> str:
    """Short name on a pick button; "±" marks a series that can be negative."""
    return INFO[sid]["short"] + (" ±" if sid in CZ else "")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_picker() -> None:
    """Places row (cocoa + 3 places with ×) and the pick buttons by category."""
    # Current selection and the colour slot of each series.
    chosen, slots = st.session_state[SERIES_KEY], st.session_state[SLOTS_KEY]
    st.html(f'<p class="crt-settings__title">{escape(txt.PICK_TITLE)}</p>')
    with st.container(horizontal=True, gap="small", vertical_alignment="center",
                      key="crt-compare-slots"):
        # Cocoa is always shown; then one slot per place, free or with a remove button.
        st.html(f'<div class="crt-slot crt-slot--cocoa">{_swatch(P["white"], "solid")}'
                f'{escape(txt.COCOA_SLOT)}</div>', width="content")
        by_place = {p: s for s, p in slots.items() if s in chosen}
        for place in range(cl.MAX_SERIES):
            sid = by_place.get(place)
            if sid is None:
                st.html(f'<div class="crt-slot crt-slot--free">{escape(txt.FREE_SLOT)}</div>',
                        width="content")
                continue
            color, dash = config.COMPARE_COLORS[place], config.COMPARE_DASHES[place]
            with st.container(horizontal=True, gap=None, vertical_alignment="center",
                              key=f"crt-slot-{place}", width="content"):
                st.html(f'<div class="crt-slot__name">{_swatch(color, dash)}'
                        f'{escape(INFO[sid]["name"])}</div>', width="content")
                st.button("×", key=f"crt_compare_rm_{sid}", on_click=_on_remove, args=(sid,),
                          type="tertiary", help=f"Remove {INFO[sid]['name']}")
        if chosen:
            st.button(txt.CLEAR_ALL, key="crt_compare_clear", on_click=_on_clear, type="tertiary")
    # Hint on free places and a warning if too many series were picked.
    free = cl.MAX_SERIES - len(chosen)
    hint = (txt.HINT_FULL if free == 0 else
            txt.HINT_FREE.format(n=free, places="place" if free == 1 else "places"))
    st.html(f'<p class="crt-pickhint">{escape(hint)}</p>')
    if st.session_state.get(WARN_KEY):
        st.warning(txt.WARN_FULL, icon=":material/info:")
    # One pill group per category; the widgets mirror the current selection.
    with st.container(horizontal=True, gap="large", key="crt-compare-picks"):
        for category, ids in config.COMPARE_CATEGORIES.items():
            key = f"crt_compare_pick_{category}_w"
            st.session_state[key] = [s for s in chosen if s in ids]
            st.pills(category, list(ids), selection_mode="multi", key=key,
                     format_func=_pick_label, on_change=_on_pick, args=(category,),
                     help=" · ".join(f"{INFO[s]['name']}: {txt.REASONS[s]}"
                                     + (f" {txt.CROSSES_ZERO_HELP}" if s in CZ else "")
                                     for s in ids))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _hover(sid: str, raw: pd.Series, indexed: bool) -> tuple[np.ndarray | None, str]:
    """customdata and hovertemplate: index value plus the value in its unit."""
    unit = INFO[sid]["unit"]
    name = INFO[sid]["short"]
    # Prices in the thousands need no decimals, FX rates around 1 need two.
    d = ",.0f" if raw.abs().median() >= 100 else ",.2f"
    if indexed:
        return raw.to_numpy(), f"{name} %{{y:.0f}} (%{{customdata:{d}}} {unit})<extra></extra>"
    return None, f"{name} %{{y:{d}}} {unit}<extra></extra>"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _end_labels(fig: go.Figure, ends: list[tuple[str, float, str]], y_range: float) -> None:
    """Names at the right end of the lines, moved apart so they do not overlap."""
    # Move labels apart if they would overlap, then draw them right of the chart.
    gap = y_range * 0.07
    placed: list[float] = []
    for name, y, color in sorted(ends, key=lambda e: e[1]):
        if placed and y - placed[-1] < gap:
            y = placed[-1] + gap
        placed.append(y)
        fig.add_annotation(x=1, xref="paper", y=y, yref="y", text=name, showarrow=False,
                           xanchor="left", xshift=6, font={"size": 11, "color": color})


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _main_figure(s: dict) -> go.Figure:
    """Indexed lines on top, one strip per series that crosses zero, one shared time axis."""
    # Indexed series in the top panel, series crossing zero in strips below.
    wide, shown, slots = s["wide"], s["shown"], st.session_state[SLOTS_KEY]
    top_ids = [c for c in shown.columns if c not in CZ]
    strips = [c for c in shown.columns if c in CZ]
    top_h, strip_h, gap = 340, 96, 40
    plot_h = top_h + len(strips) * (strip_h + gap)
    fig = go.Figure()
    # Vertical domains (0 = bottom, 1 = top) in pixels / total height: the index panel
    # on top, then one strip per zero-crossing series, each after a fixed gap.
    domains = [(1 - top_h / plot_h, 1.0)]
    # Vertical domain of each strip, from top to bottom.
    y = domains[0][0]
    for _ in strips:
        y -= gap / plot_h
        domains.append((max(y - strip_h / plot_h, 0), y))
        y -= strip_h / plot_h
    ends = []
    # Top panel: one line per indexed series, base line at 100.
    for sid in top_ids:
        color, dash, width = _style(sid, slots)
        data, tmpl = _hover(sid, wide[sid], indexed=True)
        fig.add_trace(go.Scatter(x=shown.index, y=shown[sid], mode="lines", customdata=data,
                                 hovertemplate=tmpl, line={"color": color, "dash": dash,
                                                           "width": width}, yaxis="y"))
        last = shown[sid].dropna()
        if not last.empty:
            ends.append((INFO[sid]["short"], float(last.iloc[-1]), color))
    fig.add_hline(y=100, line={"color": C["minor"], "width": 1}, yref="y")
    # Strips: one filled line per series crossing zero, with its name above.
    for i, sid in enumerate(strips, start=2):
        color, dash, width = _style(sid, slots)
        fill = color + "1A"  # 10 % opacity
        fig.add_trace(go.Scatter(x=shown.index, y=shown[sid], mode="lines", fill="tozeroy",
                                 fillcolor=fill, line={"color": color, "dash": dash, "width": 1.6},
                                 hovertemplate=f"{INFO[sid]['short']} %{{y:,.2f}} "
                                               f"{INFO[sid]['unit']}<extra></extra>",
                                 yaxis=f"y{i}"))
        fig.add_hline(y=0, line={"color": C["minor"], "width": 1}, yref=f"y{i}")
        fig.add_annotation(x=0, xref="paper", y=domains[i - 1][1], yref="paper", yanchor="bottom",
                           xanchor="left", showarrow=False, yshift=4,
                           text=f"<b>{escape(INFO[sid]['name'])}</b>  ·  "
                                f"{escape(txt.STRIP_NOTE.format(unit=INFO[sid]['unit']))}",
                           font={"size": 11})
    # Shared style; one shared x axis at the bottom, one y axis per strip.
    charts.base_layout(fig, y_title="index" if top_ids else "", y_format=",.0f",
                       height=plot_h + 56)
    fig.update_layout(margin=dict(charts.MARGIN, r=84, t=30), hoversubplots="axis",
                      hovermode="x unified")
    # The time axis sits under the lowest panel, so its dates never cover a strip title.
    fig.update_xaxes(anchor=f"y{len(domains)}" if len(domains) > 1 else "y",
                     hoverformat="%d %b %Y")
    _x_axis, y_axis = charts._axis_style()
    fig.update_layout(yaxis={"domain": domains[0]})
    for i, dom in enumerate(domains[1:], start=2):
        fig.update_layout(**{f"yaxis{i}": dict(y_axis, domain=dom, tickformat=",.4~g",
                                               nticks=4)})
    # End labels of the indexed series.
    if top_ids:
        values = shown[top_ids].to_numpy(float)
        rng = np.nanmax(values) - np.nanmin(values) if np.isfinite(values).any() else 1
        _end_labels(fig, ends, rng or 1)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _abs_figure(sid: str, wide: pd.DataFrame, slots: dict[str, int]) -> go.Figure:
    """Small chart of one series in its own unit (display "Absolute values")."""
    # One series in its own unit; zero line if it crosses zero.
    color, dash, width = _style(sid, slots)
    fig = go.Figure(go.Scatter(x=wide.index, y=wide[sid], mode="lines",
                               line={"color": color, "dash": dash, "width": width},
                               hovertemplate=f"%{{x|%d %b %Y}} · %{{y:,.2f}} {INFO[sid]['unit']}"
                                             "<extra></extra>"))
    if sid in CZ:
        fig.add_hline(y=0, line={"color": C["minor"], "width": 1})
    charts.base_layout(fig, y_title=f"{INFO[sid]['name']} · {INFO[sid]['unit']}",
                       y_format=",.4~g", height=200, hovermode="closest")
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _legend(s: dict) -> str:
    """Legend line above chart 3: line sample, name, value and note per series."""
    # Cocoa first, then the others, each with its swatch and value.
    ids = [cl.COCOA, *[c for c in s["wide"].columns if c != cl.COCOA]]
    values = cl.legend_values(s["wide"], ids, s["mode"], CZ, {k: INFO[k]["unit"] for k in ids})
    items = []
    for sid in ids:
        color, dash, _ = _style(sid, st.session_state[SLOTS_KEY])
        value, note = values[sid]
        items.append(f'<span class="crt-cmp-legend__item">{_swatch(color, dash)}'
                     f'{escape(INFO[sid]["name"])} <b>{escape(value)}</b> '
                     f'<small>{escape(note)}</small></span>')
    return f'<p class="crt-cmp-legend">{"".join(items)}</p>'


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_main_chart(s: dict) -> None:
    """Chart 3: series picker, legend and the chart in the chosen display (R3-S9)."""
    with ui.section(txt.MAIN_TITLE, txt.MAIN_TEXT, "compare-main"):
        # Series picker, then the subline with base and period.
        render_picker()
        st.html('<hr class="crt-rule">')
        if s["wide"].empty:
            ui.empty_state(txt.NO_DATA)
            return
        period = _period_text(s["period"])
        sub = (txt.SUB_INDEX.format(base=s["base"].removesuffix(" = 100"), period=period)
               if s["mode"] == "index" else txt.SUB_ABS.format(period=period))
        st.html(f'<p class="crt-subline">{escape(sub)}</p>')
        if not st.session_state[SERIES_KEY]:
            ui.empty_state(txt.NOTHING_PICKED)
        # Legend, then one indexed chart or one small chart per series in its unit.
        st.html(_legend(s))
        if s["mode"] == "index":
            charts.show(_main_figure(s), "crt-compare-chart-main")
        else:
            cols = st.columns(2)
            for i, sid in enumerate(s["wide"].columns):
                with cols[i % 2]:
                    charts.show(_abs_figure(sid, s["wide"], st.session_state[SLOTS_KEY]),
                                f"crt-compare-chart-abs-{sid}")
        ui.source_line(_refs(s["ids"]), txt.MAIN_EXTRA)
        ui.limit_note(txt.LIMIT)


# ---------- 4. Episodes ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _complete_months() -> pd.DatetimeIndex:
    """Months with a complete cocoa mean; episodes may only start and end on these."""
    return queries.compare_monthly()[cl.COCOA].dropna().index


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_episodes(period_start: date | None) -> None:
    """Fixed price episodes: how much each series moved while cocoa rose or fell (decision C5).

    Runs as a fragment, so switching the episode only reruns this section.
    """
    try:
        with ui.section(txt.EPI_TITLE, txt.EPI_TEXT, "compare-epi"):
            # Complete months, the chosen episode and its first and last month.
            months = _complete_months()
            if months.empty:
                ui.empty_state(txt.NO_DATA)
                return
            st.session_state.setdefault(EPISODE_KEY, next(iter(txt.EPISODES)))
            name = st.segmented_control(txt.EPI_LABEL, list(txt.EPISODES), key=EPISODE_KEY,
                                        required=True) or next(iter(txt.EPISODES))
            first, last = txt.EPISODES[name]
            if first == "period":
                first_m = months[months >= pd.Timestamp(period_start)][0] if period_start \
                    else months[0]
            else:
                first_m = pd.Timestamp(first)
            last_m = pd.Timestamp(last) if last else months[-1]
            # Change of every series between these months, cocoa separately.
            table, zero, missing = cl.episode_changes(queries.compare_monthly(), first_m, last_m,
                                                      CZ)
            cocoa = table[table["series_id"] == cl.COCOA]
            rest = table[table["series_id"] != cl.COCOA]
            if cocoa.empty:
                ui.empty_state(txt.NO_DATA)
                return
            # Big number for cocoa and a sentence on the largest other move.
            change = float(cocoa["change_pct"].iloc[0])
            big = f"Cocoa ×{1 + change / 100:.1f}" if change >= 0 else \
                f"Cocoa {_signed(change)} %"
            sentence = ""
            if not rest.empty:
                top = rest.loc[rest["change_pct"].abs().idxmax()]
                sentence = txt.EPI_SENTENCE.format(
                    start=fmt.fmt_month(first_m), end=fmt.fmt_month(last_m),
                    verb="rose" if change >= 0 else "fell",
                    change=f"{abs(change):,.0f} %", n=len(rest),
                    name=INFO[top["series_id"]]["name"],
                    other=f"{_signed(top['change_pct'])} %")
            st.html(f'<div class="crt-episode"><p class="crt-episode__big">{escape(big)}</p>'
                    f'<p class="crt-episode__text">{escape(sentence)}</p></div>')
            # Bar chart and notes on series that cross zero or have no data.
            charts.show(_episode_figure(table), "crt-compare-chart-episodes")
            notes = []
            if not zero.empty:
                items = "; ".join(
                    f"{INFO[r.series_id]['name']}: {_num(r.start)} → {_num(r.end)} "
                    f"{INFO[r.series_id]['unit']}" for r in zero.itertuples())
                notes.append(txt.EPI_ZERO.format(items=items.rstrip(".")))
            gone = [INFO[m]["name"] for m in missing if m in INFO]
            if gone:
                notes.append(txt.EPI_MISSING.format(names=", ".join(gone)))
            for n in notes:
                st.html(f'<p class="crt-source">{escape(n)}</p>')
            ui.source_line(_refs(config.COMPARE_IDS[1:]), txt.EPI_EXTRA)
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _num(v: float) -> str:
    """Value with up to 2 decimals and a real minus sign."""
    text = f"{abs(v):,.2f}" if abs(v) < 100 else f"{abs(v):,.0f}"
    return ("−" if v < 0 else "") + text


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _episode_figure(table: pd.DataFrame) -> go.Figure:
    """Horizontal bars of the change in % per series, cocoa highlighted in Vinho."""
    # Cocoa in Vinho, all others in the minor colour.
    names = [INFO[s]["name"] for s in table["series_id"]]
    colors = [P["vinho"] if s == cl.COCOA else C["minor"] for s in table["series_id"]]
    fig = go.Figure(go.Bar(
        y=names, x=table["change_pct"], orientation="h", marker={"color": colors},
        text=[f"{_signed(v)} %" for v in table["change_pct"]], textposition="outside",
        cliponaxis=False, textfont={"color": P["vinho"]},
        hovertemplate="%{y}: %{text}<extra></extra>"))
    # Shared style; zero line, no x axis.
    charts.base_layout(fig, height=60 + 30 * len(table), hovermode="closest")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)", ticks="")
    fig.update_xaxes(visible=False)
    fig.add_vline(x=0, line={"color": P["verde"], "width": 1})
    fig.update_layout(margin=dict(charts.MARGIN, l=170, r=64, t=8, b=8), bargap=0.35)
    return fig


# ---------- 5. Correlation ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _corr_figure(rows: pd.DataFrame, chosen: list[str]) -> go.Figure:
    """Dot plot of r per series, band −0.2 … +0.2, r and months on the right."""
    # Picked series in bold; shaded band = no meaningful link.
    names = [f"<b>{escape(INFO[s]['name'])}</b>" if s in chosen else escape(INFO[s]["name"])
             for s in rows["series_id"]]
    strong = rows["r"].abs() >= cl.NO_LINK
    fig = go.Figure()
    fig.add_shape(type="rect", x0=-cl.NO_LINK, x1=cl.NO_LINK, y0=-0.5, y1=len(rows) - 0.5,
                  fillcolor=P["areia"], line={"width": 0}, layer="below")
    # Lollipop chart: a stem from 0 to r, then the dots.
    stems_x, stems_y = [], []
    for i, r in enumerate(rows["r"]):
        stems_x += [0, r, None]
        stems_y += [i, i, None]
    fig.add_trace(go.Scatter(x=stems_x, y=stems_y, mode="lines", hoverinfo="skip",
                             line={"color": C["minor"], "width": 1.2}))
    fig.add_trace(go.Scatter(
        x=rows["r"], y=list(range(len(rows))), mode="markers", customdata=rows["series_id"],
        marker={"symbol": "square", "size": 11,
                "color": [P["vinho"] if s else P["white"] for s in strong],
                "line": {"color": [P["vinho"] if s else C["minor"] for s in strong], "width": 1.5},
                "opacity": [0.4 if u else 1 for u in rows["uncertain"]]},
        hovertemplate=[f"{INFO[s]['name']}: r = {_signed(r, 2)} over {m} months"
                       + (f"<br>{txt.UNCERTAIN}" if u else "") + "<extra></extra>"
                       for s, r, m, u in zip(rows["series_id"], rows["r"], rows["months"],
                                             rows["uncertain"])]))
    fig.add_trace(go.Scatter(
        x=[1.25] * len(rows), y=list(range(len(rows))), mode="text", hoverinfo="skip",
        text=[f"<b>{_signed(r, 2)}</b>" for r in rows["r"]], textfont={"color": P["vinho"]}))
    fig.add_trace(go.Scatter(
        x=[1.48] * len(rows), y=list(range(len(rows))), mode="text", hoverinfo="skip",
        text=[str(m) for m in rows["months"]], textfont={"size": 11}))
    # Shared style; fixed x range with room for the labels on the right.
    charts.base_layout(fig, height=50 + 30 * len(rows), hovermode="closest")
    fig.update_xaxes(range=[-1.05, 1.58], tickvals=[-1, -0.5, 0, 0.5, 1, 1.25, 1.48],
                     ticktext=["−1", "−0.5", "0", "+0.5", "+1", "r", "months"], side="top",
                     showline=False, ticks="", fixedrange=True)
    fig.update_yaxes(tickvals=list(range(len(rows))), ticktext=names, autorange="reversed",
                     gridcolor="rgba(0,0,0,0)", fixedrange=True, ticks="")
    fig.update_layout(margin=dict(charts.MARGIN, l=200, t=30, b=8), dragmode=False,
                      clickmode="event+select")
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _bold(text: str) -> str:
    """Escape a text and turn **…** into <b>…</b>."""
    parts = escape(text).split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_correlation(s: dict) -> str | None:
    """Correlation list with click, result box and what it means. Returns the clicked series."""
    with ui.section(txt.CORR_TITLE, txt.CORR_TEXT, "compare-corr"):
        # Basis toggle (changes or levels), then one correlation per series.
        st.session_state.setdefault(BASIS_KEY, "changes")
        basis = st.segmented_control("Compare", list(txt.BASIS), key=BASIS_KEY,
                                     format_func=txt.BASIS.get, required=True) or "changes"
        rows = _corr(s["start"], s["end"], basis)
        if rows.empty:
            ui.empty_state(txt.NO_DATA)
            return None
        # Left: chart (a click picks the series for the detail below). Right: verdict.
        left, right = st.columns([0.6, 0.4], gap="medium")
        clicked = None
        with left:
            event = st.plotly_chart(_corr_figure(rows, s["ids"]), width="stretch",
                                    key="crt-compare-chart-corr", config=charts.CHART_CONFIG,
                                    theme=None, on_select="rerun", selection_mode="points")
            picked = [p.get("customdata") for p in (event.selection.points if event else [])
                      if p.get("customdata") in INFO]
            clicked = picked[0] if picked else None
            note = txt.CORR_NOTE + (f" {txt.UNCERTAIN}" if rows["uncertain"].any() else "")
            st.html(f'<p class="crt-source">{escape(note)}</p>')
        with right:
            # Verdict sentence and a check on the strongest pair of other series.
            v = cl.verdict(rows, basis)
            if basis == "changes":
                text = txt.VERDICT_CHANGES.format(name=INFO[v["strongest"]]["name"],
                                                  r=_signed(v["r"], 2),
                                                  word=cl.strength_word(v["r"]))
            else:
                text = txt.VERDICT_LEVELS
            check = ""
            pair = _pair(s["start"], s["end"]) if basis == "changes" else None
            if pair:
                check = (f'<p class="crt-verdict__check">{escape(txt.CHECK.format(a=INFO[pair[0]]["name"], b=INFO[pair[1]]["name"], r=_signed(pair[2], 2)))}</p>')
            st.html(f'<div class="crt-verdict"><p class="crt-settings__title">'
                    f'{escape(txt.RESULT_LABEL)}</p><p class="crt-verdict__big">{v["count"]} of '
                    f'{v["total"]}</p><p class="crt-verdict__text">{_bold(text)}</p>{check}</div>')
            # Levels always "correlate" through common trends, so only changes can show a link;
            # if most series are in the no-link band, the page says so instead.
            no_link = basis != "changes" or v["count"] * 2 > v["total"]
            # What this means for purchasing, with a link to the Supply page.
            with st.container(key="crt-means"):
                st.html(f'<p class="crt-means__title">{escape(txt.MEANS_TITLE)}</p>'
                        f'<p class="crt-means__text">'
                        f'{escape(txt.MEANS_NO_LINK if no_link else txt.MEANS_LINK)}</p>')
                st.page_link(txt.SUPPLY_PAGE, label=txt.SUPPLY_LINK + " →")
        ui.source_line(_refs(config.COMPARE_IDS[1:]),
                       "Monthly means; only complete months.")
        ui.limit_note(txt.LIMIT)
        return clicked


# ---------- 6. Detail ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _scatter_figure(pairs: pd.DataFrame, sid: str, r: float) -> go.Figure:
    """One dot per month (change of the series vs. change of cocoa) with a least-squares line."""
    # Monthly changes as points, with a fitted line.
    unit = INFO[sid]["unit"] if sid in CZ else "%"
    fig = go.Figure(go.Scatter(
        x=pairs["x"], y=pairs["y"], mode="markers",
        marker={"symbol": "square", "size": 7, "color": P["vinho"], "opacity": 0.55},
        customdata=[fmt.fmt_month(m) for m in pairs.index],
        hovertemplate=(f"%{{customdata}}<br>{INFO[sid]['short']}: %{{x:+,.2f}} {unit}"
                       "<br>Cocoa: %{y:+.1f} %<extra></extra>")))
    line = cl.fit_line(pairs["x"], pairs["y"])
    if line:
        xs = np.array([pairs["x"].min(), pairs["x"].max()])
        fig.add_trace(go.Scatter(x=xs, y=line[0] * xs + line[1], mode="lines", hoverinfo="skip",
                                 line={"color": P["vinho"], "dash": "dash", "width": 1.4}))
    # Zero lines and shared style.
    fig.add_hline(y=0, line={"color": C["minor"], "width": 1})
    fig.add_vline(x=0, line={"color": C["minor"], "width": 1})
    charts.base_layout(fig, y_title="Cocoa, %", y_format="+.0f", height=320,
                       hovermode="closest")
    fig.update_xaxes(title={"text": f"{INFO[sid]['short']}, change in {unit}",
                            "font": {"size": 11}}, zeroline=False)
    fig.add_annotation(x=1, y=1, xref="paper", yref="paper", xanchor="right", yanchor="top",
                       text=f"<b>r = {_signed(r, 2)}</b>", showarrow=False)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _rolling_figure(roll: pd.Series, start: date | None, end: date) -> go.Figure:
    """Rolling correlation over time; the chosen period is shaded so it can be found again."""
    # Rolling correlation, the band of no meaningful link and the chosen period.
    fig = go.Figure(go.Scatter(x=roll.index, y=roll, mode="lines",
                               line={"color": P["verde"], "width": 1.6},
                               hovertemplate="%{x|%b %Y}: r = %{y:+.2f}<extra></extra>"))
    fig.add_hrect(y0=-cl.NO_LINK, y1=cl.NO_LINK, fillcolor=P["areia"], line_width=0,
                  layer="below")
    if start:
        fig.add_vrect(x0=pd.Timestamp(start), x1=pd.Timestamp(end), fillcolor=P["areia"],
                      opacity=0.6, line_width=0, layer="below")
    fig.add_hline(y=0, line={"color": C["minor"], "width": 1})
    charts.base_layout(fig, y_title="r", y_format="+.1f", height=320, hovermode="x unified")
    fig.update_yaxes(range=[-1, 1], tickvals=[-1, -0.5, 0, 0.5, 1])
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_detail(s: dict, rows: pd.DataFrame | None) -> None:
    """Detail for one series: scatter and rolling correlation, with an optional lag (R3-S9).

    Args:
        s: Settings from render_settings.
        rows: Correlations on monthly changes; the strongest one is the default series.
    """
    try:
        with ui.section(txt.DETAIL_TITLE, txt.DETAIL_TEXT, "compare-detail"):
            # Monthly changes and the series to choose from.
            chg = _changes()
            options = [sid for sid in config.COMPARE_IDS[1:]]
            if chg.empty or rows is None or rows.empty:
                ui.empty_state(txt.NO_DATA)
                return
            # Default series: the one with the strongest correlation above.
            if st.session_state.get(DETAIL_KEY) not in options:
                st.session_state[DETAIL_KEY] = rows.loc[rows["r"].abs().idxmax(), "series_id"]
            st.session_state.setdefault(LAG_KEY, 0)
            # Series and lag pickers.
            with st.container(horizontal=True, gap="medium"):
                sid = st.selectbox(txt.DETAIL_SERIES, options, key=DETAIL_KEY,
                                   format_func=lambda x: INFO[x]["name"], width=280)
                lag = st.segmented_control(txt.LAG_LABEL, list(txt.LAGS), key=LAG_KEY,
                                           format_func=txt.LAGS.get, required=True) or 0
            # Pairs of changes with the chosen lag; too few months: no chart.
            pairs = cl.lagged_pairs(chg, sid, lag, s["start"], s["end"])
            if len(pairs) < 3:
                ui.empty_state(txt.TOO_FEW)
                return
            # Correlation and its sentence.
            r = float(pairs["x"].corr(pairs["y"]))
            sentence = cl.detail_sentence(INFO[sid]["name"], r, len(pairs), lag,
                                          _period_text(s["period"]))
            if sid == "cftc_net_noncomm":
                sentence += " " + txt.CFTC_NOTE
            st.html(f'<p class="crt-explain">{escape(sentence)}</p>')
            # Scatter left, rolling correlation right, then sources.
            left, right = st.columns(2, gap="medium")
            how = f"change in {INFO[sid]['unit']}" if sid in CZ else "change in %"
            with left:
                ui.section_title(txt.SCATTER_TITLE,
                                 txt.SCATTER_TEXT.format(name=INFO[sid]["short"], how=how))
                charts.show(_scatter_figure(pairs, sid, r), "crt-compare-chart-scatter")
            with right:
                ui.section_title(txt.ROLL_TITLE, txt.ROLL_TEXT)
                roll = cl.rolling_corr(chg, sid, lag)
                charts.show(_rolling_figure(roll, s["start"], s["end"]),
                            "crt-compare-chart-rolling")
            ui.source_line(_refs([sid]), "Monthly means; only complete months.")
            ui.limit_note(txt.LIMIT)
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# ---------- 7. Good to know ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_know() -> None:
    """Closing note with a link to the Data page."""
    with ui.section(txt.KNOW_TITLE, txt.KNOW_TEXT, "compare-know", boxed=False):
        st.page_link(txt.DATA_PAGE, label=txt.DATA_LINK, icon=":material/arrow_forward:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def main() -> None:
    """Build the page in mockup order."""
    render_head()
    last_day = queries.last_price_date()
    if last_day is None:
        ui.empty_state(txt.NO_DATA)
        return
    s = render_settings(last_day)
    render_main_chart(s)
    render_episodes(s["start"])
    clicked = render_correlation(s)
    # A click in the correlation list picks the detail series, once per click.
    if clicked and clicked != st.session_state.get(DETAIL_CLICK_KEY):
        st.session_state[DETAIL_CLICK_KEY] = clicked
        st.session_state[DETAIL_KEY] = clicked
    elif not clicked:
        st.session_state[DETAIL_CLICK_KEY] = None
    # The detail always works on changes, whatever basis the list above shows.
    rows = _corr(s["start"], s["end"], "changes")
    render_detail(s, rows)
    render_know()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
main()
