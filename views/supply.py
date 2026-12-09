"""Supply & climate page, built after mockup Supply V2 and Technischer_Plan_Supply.md.

Answers the buyer's question: is a supply problem building up in West Africa that
can drive the price? Sections in page order: head, settings, where the cocoa grows
(facts, maps, share, locations), conditions of the last 30 days, price and weather
on one time axis (chart 2), this year against the normal range, El Niño index,
every month since 2000, how to read this page.

Stories: R1-S1, R1-S2, R1-S3, R2, R3-S2, R3-S6, R3-S7, R3-S8, R4-S1, R4, R4-S7.
Data only through cocoa_risk/queries.py, calculations in cocoa_risk/supply_logic.py,
fixed texts in cocoa_risk/content_supply.py, layout pieces from cocoa_risk/ui.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import json
from datetime import date
from html import escape

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_risk import charts, config, facts, queries, references, state, ui
from cocoa_risk import content_supply as txt
from cocoa_risk import formatting as fmt
from cocoa_risk import supply_logic as sl

C = config.CHART_COLORS
P = config.PALETTE
PAGE = "supply"
COUNTRY_KEY = "crt_supply_country"
VARIABLE_KEY = "crt_supply_variable"
LAYERS_KEY = "crt_supply_layers"
COMPARE_KEY = "crt_supply_compare_year"
SEASON_KEY = "crt_supply_share_season"
POINT_KEY = "crt_supply_point"
# Last selection seen in the table and in the point map: only a change there acts, and
# a deselection clears the highlight (team feedback: it stayed after deselecting).
PREV_KEYS = {"table": "crt_supply_prev_table", "map": "crt_supply_prev_map"}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _pick(source: str, pid: str | None) -> None:
    """Apply a new selection (or deselection, pid None) from the table or the map."""
    if st.session_state.get(PREV_KEYS[source]) == pid:
        return
    st.session_state[PREV_KEYS[source]] = pid
    if pid is not None or st.session_state.get(POINT_KEY) is not None:
        st.session_state[POINT_KEY] = pid
        st.rerun()
VALUES_KEY = "crt_supply_heat_values"
GEO_FILE = config.ASSETS_DIR / "geo" / "africa_110m.geojson"
ZOOM_LON, ZOOM_LAT = (-9.0, 1.6), (3.9, 11.4)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _page_exists(page: str) -> bool:
    """True if the page is registered in the navigation (config.NAV_ITEMS)."""
    return any(item["file"] == page for item in config.NAV_ITEMS)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _signed(value: float, decimals: int = 0) -> str:
    """+59 / −12 with a real minus sign."""
    return f"{value:+.{decimals}f}".replace("-", "−")


# ---------- Cached helpers (simple parameters only) ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _geojson() -> dict:
    """Outlines of the African countries (Natural Earth 1:110m, stored in assets/geo)."""
    return json.loads(GEO_FILE.read_text(encoding="utf-8"))


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _monthly(country: str, variable: str) -> pd.DataFrame:
    """Monthly anomaly of the whole history for one country and variable."""
    column = sl.VARIABLES[variable][0]
    return sl.monthly_anomaly(queries.weather_daily(country)[column], variable)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _band(country: str, variable: str) -> pd.DataFrame:
    """Normal band 1991–2020 of the season profile."""
    column = sl.VARIABLES[variable][0]
    return sl.normal_band(queries.weather_daily(country)[column], variable)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.cache_data(show_spinner=False)
def _points() -> pd.DataFrame:
    """Last 30 days at each of the 6 locations."""
    return sl.points_last30(queries.weather_points_daily(), queries.weather_points())


# ---------- 1. Head ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_head() -> None:
    """Kicker, question as title and one sentence (R1)."""
    ui.page_head(txt.KICKER, txt.TITLE, txt.INTRO)


# ---------- 2. Settings ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_settings(last_day: date) -> dict:
    """Settings bar: country, variable (page own) and period (shared across pages, R4-S7).

    Returns:
        Dict with country, variable, period, start, end.
    """
    # Defaults: Côte d'Ivoire and rain; the period is shared with the other pages.
    st.session_state.setdefault(COUNTRY_KEY, "CIV")
    st.session_state.setdefault(VARIABLE_KEY, "rain")
    with ui.settings_bar(PAGE):
        country = st.segmented_control("Country", list(txt.COUNTRIES), key=COUNTRY_KEY,
                                       format_func=txt.COUNTRIES.get, required=True)
        variable = st.segmented_control("Variable", list(txt.VARIABLES), key=VARIABLE_KEY,
                                        format_func=txt.VARIABLES.get, required=True)
        period = state.shared_segmented(
            "period", txt.PERIODS, PAGE, label="Period", default=txt.DEFAULT_PERIOD,
            format_func=lambda c: txt.PERIOD_LABELS.get(c, c))
    return {"country": country or "CIV", "variable": variable or "rain", "period": period,
            "start": sl.period_start(period, last_day), "end": last_day}


# ---------- 3. Where the cocoa grows ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _outline_trace(features: list[dict], fill: str, line: str, width: float) -> go.Scatter:
    """All polygons of the given countries as one filled line trace (lon = x, lat = y)."""
    # All country outlines as one line trace; None breaks the line between two shapes.
    xs: list[float | None] = []
    ys: list[float | None] = []
    for feature in features:
        geom = feature["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for polygon in polygons:
            ring = polygon[0]  # outer ring; the 1:110m outlines have no relevant holes
            xs += [pt[0] for pt in ring] + [None]
            ys += [pt[1] for pt in ring] + [None]
    return go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=fill,
                      line={"color": line, "width": width}, hoverinfo="skip")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _africa_figure() -> go.Figure:
    """Africa in Areia, Côte d'Ivoire and Ghana in Vinho, a box around the zoomed map."""
    # Côte d'Ivoire and Ghana in Vinho, the rest of Africa in Areia.
    feats = _geojson()["features"]
    core = [f for f in feats if f["properties"]["iso"] in ("CIV", "GHA")]
    rest = [f for f in feats if f["properties"]["iso"] not in ("CIV", "GHA")]
    fig = go.Figure(_outline_trace(rest, P["areia"], C["minor"], 0.5))
    fig.add_trace(_outline_trace(core, P["vinho"], P["vinho"], 0.5))
    # Box that marks the area of the zoomed map next to it.
    lon0, lon1 = ZOOM_LON
    lat0, lat1 = ZOOM_LAT
    fig.add_trace(go.Scatter(x=[lon0, lon1, lon1, lon0, lon0], y=[lat0, lat0, lat1, lat1, lat0],
                             mode="lines", line={"color": P["vinho"], "width": 1.5},
                             hoverinfo="skip"))
    return charts.map_layout(fig, (-19, 52), (-36, 38), height=340)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _points_figure(points: pd.DataFrame, country: str, selected: str | None) -> go.Figure:
    """The two countries with the 6 weather points and the export ports."""
    near = ("LBR", "GIN", "MLI", "BFA", "TGO", "SLE", "BEN")
    feats = _geojson()["features"]
    fig = go.Figure(_outline_trace([f for f in feats if f["properties"]["iso"] in near],
                                   P["white"], C["minor"], 0.8))
    fig.add_trace(_outline_trace([f for f in feats if f["properties"]["iso"] in ("CIV", "GHA")],
                                 P["areia"], C["second"], 0.8))
    shown = points["country"].eq(country) if country != "both" else points["country"].notna()
    colors = [(C["main"] if r < 0 else C["minor"]) if s else P["white"]
              for r, s in zip(points["rain_pct"], shown)]
    sizes = [18 if pid == selected else 13 for pid in points["point_id"]]
    fig.add_trace(go.Scatter(
        x=points["lon"], y=points["lat"], mode="markers",
        customdata=points["point_id"],
        marker={"size": sizes, "color": colors,
                "line": {"color": [C["main"] if s else C["minor"] for s in shown], "width": 1.5}},
        hovertext=[f"{n}: {m:,.0f} mm in 30 days, normal {nm:,.0f} mm ({_signed(r)} %)"
                   for n, m, nm, r in zip(points["name"], points["rain_mm"], points["rain_norm"],
                                          points["rain_pct"])],
        hoverinfo="text", name="Weather points"))
    # Labels as annotations with a fixed side per point and a light background, so
    # they never cross each other, the markers or the borders.
    for pid, n, r, lon, lat in zip(points["point_id"], points["name"], points["rain_pct"],
                                   points["lon"], points["lat"]):
        side = txt.POINT_LABEL_POS.get(pid, "right")
        fig.add_annotation(
            x=lon, y=lat, text=f"{escape(n)} {_signed(r)}&nbsp;%", showarrow=False,
            # "above"/"below" start just left of the point and run to the right, so
            # points near the western border of Ghana keep their label inside Ghana.
            xanchor="right" if side == "left" else "left",
            yanchor={"above": "bottom", "below": "top"}.get(side, "middle"),
            xshift={"right": 11, "left": -11}.get(side, -7),
            yshift={"above": 9, "below": -9}.get(side, 0),
            font={"size": 11, "color": P["vinho"]}, bgcolor="rgba(237, 235, 228, 0.85)",
            borderpad=1)
    ports = pd.DataFrame(txt.PORTS)
    fig.add_trace(go.Scatter(
        x=ports["lon"], y=ports["lat"], mode="markers", hoverinfo="text",
        hovertext=[f"{n}, export port" for n in ports["name"]],
        marker={"symbol": "square-open", "size": 7, "color": P["verde"]}, name="Ports"))
    for name, lon, lat in (("CÔTE D'IVOIRE", -5.6, 8.3), ("GHANA", -1.0, 8.6)):
        fig.add_trace(go.Scatter(x=[lon], y=[lat], mode="text", text=[name],
                                 textfont={"size": 11, "color": P["verde"]}, hoverinfo="skip"))
    return charts.map_layout(fig, ZOOM_LON, ZOOM_LAT, height=400)


# Maps and the share bar: no toolbar (nothing to zoom or save there).
MAP_CONFIG: dict = {**charts.CHART_CONFIG, "displayModeBar": False}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _map(fig: go.Figure, key: str) -> None:
    """Show a map figure without the Plotly toolbar (it would cover the small maps)."""
    st.plotly_chart(fig, width="stretch", key=key, config=MAP_CONFIG, theme=None)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _box_note(body: str, name: str) -> None:
    """Caption at the foot of one of the three boxes: same size in all three, and pushed to
    the bottom, so the three captions start on one line."""
    with st.container(key=f"crt-boxnote-{name}"):
        st.html(f'<div class="crt-boxnote">{body}</div>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_share() -> None:
    """Share of Côte d'Ivoire and Ghana in world production, season selectable (R1-S1, R4)."""
    try:
        st.html(f'<p class="crt-settings__title">{escape(txt.SHARE_TITLE)}</p>')
        # Season toggle, then the share as a big number with a sentence.
        st.session_state.setdefault(SEASON_KEY, txt.SHARE_SEASONS[0])
        season = st.segmented_control("Season", txt.SHARE_SEASONS, key=SEASON_KEY, required=True,
                                      label_visibility="collapsed") or txt.SHARE_SEASONS[0]
        sh = sl.share(season)
        st.html(f'<p class="crt-share__big">{sh["both"]:.0f} %</p><p class="crt-share__text">'
                + escape(txt.SHARE_TEXT.format(season=season, both=sh["tonnes_both"],
                                               world=sh["tonnes_world"])) + "</p>")
        # Stacked bar: Côte d'Ivoire, Ghana and the rest of the world.
        fig = go.Figure()
        for part, name, color in (("civ", "Côte d'Ivoire", C["main"]), ("gha", "Ghana", C["second"]),
                                  ("rest", "Rest of world", C["grid"])):
            fig.add_trace(go.Bar(x=[sh[part]], y=[""], orientation="h", name=name,
                                 marker={"color": color}, hovertemplate=f"{name}: %{{x:.0f}} %"
                                 "<extra></extra>"))
        fig.update_layout(barmode="stack", height=40, margin={"l": 0, "r": 0, "t": 0, "b": 0},
                          paper_bgcolor=P["white"], plot_bgcolor=P["white"], showlegend=False,
                          xaxis={"visible": False, "range": [0, 100], "fixedrange": True},
                          yaxis={"visible": False, "fixedrange": True})
        _map(fig, "crt-supply-share")
        st.html('<p class="crt-share__parts">'
                + "".join(f'<span><b>{sh[k]:.0f}\u00a0%</b>{escape(n)}</span>' for k, n in
                          (("civ", "Côte d'Ivoire"), ("gha", "Ghana"), ("rest", "Rest of world")))
                + "</p>")
        # Source note; the 2022/23 column is marked "Estimates" in the ICCO bulletin.
        status = " (labelled “Estimates” in the bulletin)" if season == "2022/23" else ""
        note = txt.SHARE_NOTE.format(source=references.short("icco_2025"), season=season,
                                     status=status)
        _box_note(f"<p>{escape(note)}</p>", "share")
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _points_table(points: pd.DataFrame, selected: str | None) -> None:
    """Table of the locations of the chosen country; the selected one is highlighted."""
    # Table of the 30-day values per location, with units in the column names.
    table = pd.DataFrame({
        "Location": points["name"],
        "Country": points["country"].map(txt.COUNTRIES),
        "Lat / Lon": [f"{a:.2f}, {b:.2f}" for a, b in zip(points["lat"], points["lon"])],
        "Rain, last 30 days [mm]": points["rain_mm"].round(0),
        "Normal [mm]": points["rain_norm"].round(0),
        "Rain vs. normal [%]": points["rain_pct"].round(0),
        "Temp. vs. normal [°C]": points["temp_diff"].round(1),
    })
    # Highlight the row of the selected location.
    styler = table.style.apply(
        lambda row: [f"background-color: {P['areia']}; font-weight: 700"
                     if points.iloc[row.name]["point_id"] == selected else "" for _ in row],
        axis=1)
    event = st.dataframe(
        styler, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
        key="crt-supply-points-table",
        column_config={
            "Rain, last 30 days [mm]": st.column_config.NumberColumn(format="%.0f"),
            "Normal [mm]": st.column_config.NumberColumn(format="%.0f"),
            "Rain vs. normal [%]": st.column_config.NumberColumn(format="%+.0f"),
            "Temp. vs. normal [°C]": st.column_config.NumberColumn(format="%+.1f"),
        })
    # A selected or deselected row updates the shared selection.
    rows = event.selection.rows if event and event.selection else []
    _pick("table", points.iloc[rows[0]]["point_id"] if rows else None)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_geography(s: dict) -> None:
    """Facts, Africa map, zoomed map with the 6 points, share and the table of locations."""
    with ui.section(txt.GEO_TITLE, txt.GEO_TEXT, "supply-geo", boxed=False):
        # Three fixed facts from the ICCO tonnes (share, harvest drop, crop size).
        sh, icco = sl.share("2022/23"), references.short("icco_2025")
        drop = sl.harvest_change()
        a = sum(facts.ICCO_PRODUCTION["2022/23"][k] for k in ("CIV", "GHA")) / 1000
        b = sum(facts.ICCO_PRODUCTION["2023/24"][k] for k in ("CIV", "GHA")) / 1000
        ui.metric_row([
            ui.Metric(txt.FACT_SHARE, f"{facts.SHARE_TEXT} ({sh['both']:.0f} %)",
                      txt.FACT_SHARE_NOTE.format(season="2022/23", source=icco)),
            ui.Metric(txt.FACT_DROP, fmt.fmt_pct(drop, 0),
                      txt.FACT_DROP_NOTE.format(a=a, b=b, source=icco)),
            ui.Metric(txt.FACT_CROP, facts.CIV_MAIN_CROP.text,
                      txt.FACT_CROP_NOTE.format(mid=facts.CIV_MID_CROP.text,
                                                source=references.parenthetical("icco_faq"))),
        ], key="supply-facts")
        # Locations and the currently selected one (map and table share it).
        points = _points()
        selected = st.session_state.get(POINT_KEY)
        cols = st.columns(3, gap="small")  # same grid as the 3 key figures above (team decision 26.11.)
        # Box 1: Africa map with the zoom area.
        with cols[0], st.container(key="crt-box-supply-africa", height="stretch"):
            st.html(f'<p class="crt-settings__title">{escape(txt.AFRICA_TITLE)}</p>')
            _map(_africa_figure(), "crt-supply-map-africa")
            _box_note(f"<p>{escape(txt.AFRICA_LEGEND)}</p>", "africa")
        # Box 2: zoomed map with the six weather points; a click selects one.
        with cols[1], st.container(key="crt-box-supply-points", height="stretch"):
            st.html(f'<p class="crt-settings__title">{escape(txt.POINTS_TITLE)}</p>')
            if points.empty:
                ui.empty_state(txt.NO_WEATHER)
            else:
                event = st.plotly_chart(_points_figure(points, s["country"], selected),
                                        width="stretch", key="crt-supply-map-points",
                                        config=MAP_CONFIG, theme=None,
                                        on_select="rerun", selection_mode="points")
                picked = [p.get("customdata") for p in (event.selection.points if event else [])
                          if p.get("customdata")]
                _pick("map", picked[0] if picked else None)
                marks = {"dry": f'<span style="color:{C["main"]}">●</span>',
                         "wet": f'<span style="color:{C["minor"]}">●</span>',
                         "port": f'<span style="color:{P["verde"]}">□</span>'}
                legend = "".join(f"<span>{marks[k]} {escape(t)}</span>"
                                 for k, t in txt.POINTS_LEGEND)
                _box_note(f'<p class="crt-boxnote__items">{legend}</p>'
                          f'<p>{escape(txt.POINTS_HINT)}</p>', "points")
        # Box 3: share of world production.
        with cols[2], st.container(key="crt-box-supply-share", height="stretch"):
            render_share()
        # Table of the locations of the chosen country.
        if not points.empty:
            shown = points if s["country"] == "both" else points[points["country"] == s["country"]]
            with st.container(key="crt-box-supply-table"):
                _points_table(shown.reset_index(drop=True), selected)
        # ICCO is already cited in the boxes above, so it is not repeated here (once per block).
        ui.source_line(["open_meteo", "era5", "natural_earth"], txt.TABLE_EXTRA)


# ---------- 4. Conditions in the last 30 days ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_conditions(s: dict) -> None:
    """Rain, temperature and El Niño now, each with its date (R3-S7); same numbers as Home."""
    country = s["country"]
    with ui.section(txt.COND_TITLE, txt.COND_TEXT.format(country=txt.COUNTRY_NAMES[country]),
                    "supply-cond", boxed=False):
        # Newest rain, temperature and El Niño value, each as a key figure.
        rain, temp, enso = (queries.weather(country, "rain"), queries.weather(country, "temperature"),
                            queries.enso())
        metrics = []
        if not rain.empty:
            r = rain.iloc[-1]
            metrics.append(ui.Metric(
                f"{sl.label(r['anomaly'], 'rain')} · {txt.COND_RAIN}", fmt.fmt_pct(r["anomaly"], 0),
                txt.COND_RAIN_NOTE.format(value=r["value"], norm=r["norm"],
                                          day=fmt.fmt_day(r["date"].date()))))
        if not temp.empty:
            t = temp.iloc[-1]
            metrics.append(ui.Metric(
                f"{sl.label(t['anomaly'], 'temperature')} · {txt.COND_TEMP}",
                f"{_signed(t['anomaly'], 1)} °C",
                txt.COND_TEMP_NOTE.format(value=t["value"], day=fmt.fmt_day(t["date"].date()))))
        roni = phase = None
        if not enso.empty:
            e = enso.iloc[-1]
            roni, phase = float(e["roni"]), e["phase"]
            metrics.append(ui.Metric(f"{phase} · {txt.COND_ENSO}", _signed(roni, 2),
                                     txt.COND_ENSO_NOTE.format(season=e["season"],
                                                               year=e["month"].year)))
        if not metrics:
            ui.empty_state(txt.NO_WEATHER)
            return
        ui.metric_row(metrics, key="supply-cond")
        # One sentence on the locations, then the sources.
        points = _points()
        if not points.empty:
            shown = points if country == "both" else points[points["country"] == country]
            st.html(f'<p class="crt-explain">{escape(sl.conditions_sentence(shown, roni, phase))}</p>')
        ui.source_line(["open_meteo", "noaa_roni"], txt.COND_EXTRA)


# ---------- 5. Chart 2: price and weather ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _main_figure(prices: pd.DataFrame, monthly: pd.DataFrame, enso: pd.DataFrame, variable: str,
                 layers: list[str]) -> go.Figure:
    """Price (top) and monthly weather anomaly (bottom) on one time axis (R3-S2)."""
    # Top panel: cocoa price.
    fig = charts.two_panels(270, 170)
    fig.add_trace(go.Scatter(x=prices["date"], y=prices["close"], mode="lines", name="Cocoa price",
                             line={"color": C["main"], "width": 1.3},
                             hovertemplate="%{y:,.0f} USD/t<extra></extra>"), row=1, col=1)
    # Bottom panel: monthly rain or temperature vs. normal, with hover text per month.
    rain = variable == "rain"
    bad = (monthly["anomaly"] < 0) if rain else (monthly["anomaly"] > 0)  # drier / warmer
    roni = enso.set_index("month")["roni"] if not enso.empty else pd.Series(dtype=float)
    phases = enso.set_index("month")["phase"] if not enso.empty else pd.Series(dtype=object)
    texts = []
    for _, m in monthly.iterrows():
        value = (f"{_signed(m['anomaly'])} % rain vs. normal" if rain
                 else f"{_signed(m['anomaly'], 1)} °C vs. normal")
        extra = f" (so far, {int(m['days'])} days)" if m["partial"] else ""
        r = roni.get(m["month"])
        enso_text = f" · RONI {_signed(r, 2)} ({phases.get(m['month'])})" if r is not None else ""
        texts.append(f"{m['month']:%b %Y}: {value}{extra}{enso_text}")
    fig.add_trace(go.Bar(
        x=monthly["month"] + pd.Timedelta(days=14), y=monthly["anomaly"],
        marker={"color": [C["main"] if b else C["minor"] for b in bad],
                "opacity": [0.5 if p else 1 for p in monthly["partial"]]},
        text=texts, textposition="none", hovertemplate="%{text}<extra></extra>",
        name="Weather"), row=2, col=1)
    # Optional layer: shaded El Niño / La Niña phases, labelled if wide enough.
    if txt.LAYER_ENSO in layers and not enso.empty:
        runs = sl.enso_phases(enso)
        charts.phase_bands(fig, runs, rows=(1, 2))
        for start, end, phase in runs:
            if (end - start).days >= 120:  # label only phases wide enough for the text
                fig.add_annotation(x=start, y=0, xref="x", yref="y domain", xanchor="left",
                                   yanchor="bottom", text=phase.upper(), showarrow=False,
                                   font={"size": 10, "color": P["verde"]},
                                   bgcolor="rgba(255,255,255,0.8)")
    # Optional layer: price high and the most extreme weather month.
    if txt.LAYER_EXTREMES in layers and not prices.empty and not monthly.empty:
        top = prices.loc[prices["close"].idxmax()]
        fig.add_annotation(x=top["date"], y=top["close"], text=f"High {top['close']:,.0f} · "
                           f"{fmt.fmt_day(top['date'].date())}", showarrow=True, arrowhead=0,
                           ax=30, ay=-18, font={"size": 11, "color": P["vinho"]},
                           bgcolor=P["white"], row=1, col=1)
        worst = monthly.loc[monthly["anomaly"].idxmin() if rain else monthly["anomaly"].idxmax()]
        label = (f"{worst['month']:%b %Y}: {_signed(worst['anomaly'])} %" if rain
                 else f"{worst['month']:%b %Y}: {_signed(worst['anomaly'], 1)} °C")
        fig.add_annotation(x=worst["month"] + pd.Timedelta(days=14), y=worst["anomaly"],
                           text=label, showarrow=True, arrowhead=0, ax=40,
                           ay=14 if rain else -14, font={"size": 11, "color": P["vinho"]},
                           bgcolor=P["white"], row=2, col=1)
    # Shared style and units of both panels.
    charts.base_layout(fig, y_title="USD/t", height=440, hovermode="x unified")
    unit = "%" if rain else "°C"
    fig.update_yaxes(ticksuffix=f" {unit}", tickformat="+.0f" if rain else "+.1f", row=2, col=1)
    fig.add_annotation(xref="paper", yref="y2 domain", x=0, y=1, xanchor="left", yanchor="bottom",
                       yshift=4, showarrow=False, font={"size": 11},
                       text="Rain vs. normal, %" if rain else "Temperature vs. normal, °C")
    fig.update_xaxes(hoverformat="%d %b %Y")
    fig.update_layout(bargap=0.15)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_price_weather(s: dict) -> None:
    """Chart 2: cocoa price and the weather of the chosen country on one time axis."""
    # Prices, monthly weather and El Niño of the chosen period.
    country, variable = s["country"], s["variable"]
    prices = queries.price(s["start"], s["end"])
    monthly = _monthly(country, variable)
    monthly = monthly[monthly["month"] >= pd.Timestamp(s["start"]).to_period("M").to_timestamp()]
    enso = queries.enso(s["start"], s["end"])
    title_text = txt.MAIN_TEXT.format(variable=txt.VARIABLES[variable].lower(),
                                      country=txt.COUNTRY_NAMES[country],
                                      start=f"{s['start']:%B %Y}", end=fmt.fmt_day(s["end"]))
    with ui.section(txt.MAIN_TITLE, title_text, "supply-main"):
        # Layer toggles, the chart, a sentence on the period and the sources.
        if prices.empty or monthly.empty:
            ui.empty_state(txt.NO_WEATHER)
            return
        st.session_state.setdefault(LAYERS_KEY, list(txt.LAYERS))
        layers = st.pills("Show", txt.LAYERS, key=LAYERS_KEY, selection_mode="multi",
                          label_visibility="collapsed") or []
        charts.show(_main_figure(prices, monthly, enso, variable, layers), "crt-supply-chart-main")
        st.html(f'<p class="crt-explain">{escape(sl.period_sentence(prices, monthly, variable))}</p>')
        ui.limit_note(txt.MAIN_LIMIT)
        how = "sum" if variable == "rain" else "mean"
        ui.source_line(["yahoo_ccf", "open_meteo", "noaa_roni"], txt.MAIN_EXTRA.format(how=how))


# ---------- 6. Season against the normal range ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_season(country: str, variable: str) -> None:
    """This year (and a comparison year) against the normal band 1991–2020."""
    try:
        name = txt.COUNTRY_NAMES[country]
        with ui.section(txt.SEASON_TITLE[variable], txt.SEASON_TEXT[variable].format(country=name),
                        "supply-season"):
            # Daily values of this year and the normal band 1991-2020.
            daily = queries.weather_daily(country)[sl.VARIABLES[variable][0]]
            band = _band(country, variable)
            if daily.dropna().empty or band.empty:
                ui.empty_state(txt.NO_WEATHER)
                return
            # Compare with one of the last six years (optional).
            year = daily.dropna().index[-1].year
            years = [str(y) for y in range(year - 6, year)]
            st.session_state.setdefault(COMPARE_KEY, str(txt.COMPARE_DEFAULT)
                                        if str(txt.COMPARE_DEFAULT) in years else txt.COMPARE_NONE)
            other = st.pills(txt.COMPARE_LABEL, [txt.COMPARE_NONE] + years, key=COMPARE_KEY,
                             selection_mode="single")
            unit = sl.VARIABLES[variable][2]
            # Normal range p10-p90 as a shaded band, average as a dashed line.
            x = [sl.day_to_date(d) for d in band.index]
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=x, y=band["high"], mode="lines", line={"width": 0},
                                     hoverinfo="skip", showlegend=False))
            fig.add_trace(go.Scatter(x=x, y=band["low"], mode="lines", line={"width": 0},
                                     fill="tonexty", fillcolor=P["areia"],
                                     name="Normal range (10th–90th percentile)", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=x, y=band["mean"], mode="lines", name="Average 1991–2020",
                                     line={"color": C["minor"], "dash": "dot", "width": 1.5},
                                     hovertemplate=f"Average %{{y:,.1f}} {unit}<extra></extra>"))
            # Optional comparison year, then the current year on top.
            if other and other != txt.COMPARE_NONE:
                prof = sl.season_profile(daily, variable, int(other))
                fig.add_trace(go.Scatter(x=[sl.day_to_date(d) for d in prof.index], y=prof,
                                         mode="lines", name=other,
                                         line={"color": C["second"], "dash": "dash", "width": 1.5},
                                         hovertemplate=f"{other}: %{{y:,.1f}} {unit}<extra></extra>"))
            prof = sl.season_profile(daily, variable, year)
            fig.add_trace(go.Scatter(x=[sl.day_to_date(d) for d in prof.index], y=prof,
                                     mode="lines", name=str(year),
                                     line={"color": C["main"], "width": 2},
                                     hovertemplate=f"{year}: %{{y:,.1f}} {unit}<extra></extra>"))
            # Shared style, months on the x axis, legend below.
            charts.base_layout(fig, y_title=unit, height=340, y_format=",.0f" if variable == "rain"
                               else ".1f")
            fig.update_xaxes(tickformat="%b", hoverformat="%d %b", dtick="M2")
            fig.update_layout(showlegend=True, legend={"orientation": "h", "x": 0, "y": -0.15,
                                                       "yanchor": "top", "font": {"size": 12}})
            charts.show(fig, "crt-supply-chart-season")
            st.html(f'<p class="crt-explain">'
                    f'{escape(sl.season_sentence(daily, variable, band, name))}</p>')
            ui.source_line(["open_meteo"], txt.SEASON_EXTRA)
    except Exception:  # noqa: BLE001 - same guard as ui.safe_section, inside the fragment
        st.error(ui.SECTION_ERROR, icon=":material/error:")


# ---------- 7. El Niño index ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_enso(s: dict) -> None:
    """Monthly El Niño index (RONI) in the period, with the ±0.5 thresholds."""
    with ui.section(txt.ENSO_TITLE, txt.ENSO_TEXT, "supply-enso"):
        # Bars per season: El Niño dark, La Niña light, neutral in grid colour.
        enso = queries.enso(s["start"], s["end"])
        if enso.empty:
            ui.empty_state(txt.NO_WEATHER)
            return
        colors = [C["main"] if p == "El Niño" else C["minor"] if p == "La Niña" else C["grid"]
                  for p in enso["phase"]]
        text = [f"{r['season']} season, centred on {r['month']:%B %Y}: {_signed(r['roni'], 2)} "
                f"({r['phase']})" for _, r in enso.iterrows()]
        fig = go.Figure(go.Bar(x=enso["month"] + pd.Timedelta(days=14), y=enso["roni"],
                               marker={"color": colors, "line": {"color": C["minor"], "width": 0.5}},
                               text=text, textposition="none",
                               hovertemplate="%{text}<extra></extra>"))
        # Thresholds ±0.5 with their names, and the latest value labelled.
        for y, name in ((0.5, "El Niño"), (-0.5, "La Niña")):
            fig.add_hline(y=y, line={"color": C["second"], "width": 1, "dash": "dash"})
            fig.add_annotation(xref="paper", x=1.005, xanchor="left", y=y, text=name,
                               showarrow=False, font={"size": 11, "color": P["verde"]})
        last = enso.iloc[-1]
        fig.add_annotation(x=last["month"] + pd.Timedelta(days=14), y=last["roni"],
                           text=f"<b>{_signed(last['roni'], 2)}</b> {last['season']} "
                                f"{last['month'].year}", showarrow=False, yshift=12,
                           xanchor="right", font={"size": 11, "color": P["vinho"]})
        # Shared style, then chart, sentence and sources.
        charts.base_layout(fig, y_title="RONI", y_format="+.1f", height=320, hovermode="closest")
        fig.update_layout(margin={"r": 70}, bargap=0.1)
        charts.show(fig, "crt-supply-chart-enso")
        st.html(f'<p class="crt-explain">{escape(sl.enso_sentence(enso))}</p>')
        ui.source_line(["noaa_roni", "reuters_2026"], txt.ENSO_EXTRA)


# ---------- 8. Every month since 2000 ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@ui.safe_section
def render_heatmap(s: dict) -> None:
    """Monthly anomaly of every month since 2000 (always all years)."""
    country, variable = s["country"], s["variable"]
    rain = variable == "rain"
    with ui.section(txt.HEAT_TITLE[variable],
                    txt.HEAT_TEXT.format(country=txt.COUNTRY_NAMES[country]), "supply-heat"):
        # Monthly anomalies as a years x months table since 2000.
        monthly = _monthly(country, variable)
        if monthly.empty:
            ui.empty_state(txt.NO_WEATHER)
            return
        last_year = int(monthly["month"].dt.year.max())
        table = sl.heatmap_table(monthly, 2000, last_year)
        st.session_state.setdefault(VALUES_KEY, True)
        show_values = st.toggle(txt.HEAT_VALUES, key=VALUES_KEY)
        # Cell texts and hover texts.
        z = table.to_numpy(dtype=float)
        decimals = 0 if rain else 1
        cells = [["" if np.isnan(v) else _signed(v, decimals) for v in row] for row in z]
        hover = [[f"{m} {y}: " + ("no data" if np.isnan(v) else
                                  (f"{_signed(v)} % rain vs. normal" if rain
                                   else f"{_signed(v, 1)} °C vs. normal"))
                  for m, v in zip(sl.MONTHS, row)] for y, row in zip(table.index, z)]
        # Colour scale capped at ±60 % (rain) or ±1.5 °C (temperature).
        limit = 60 if rain else 1.5
        # Rain: drier = Vinho, wetter = Verde. Temperature: warmer = Vinho, cooler = Verde.
        scale = ([[0, C["main"]], [0.5, P["white"]], [1, C["second"]]] if rain
                 else [[0, C["second"]], [0.5, P["white"]], [1, C["main"]]])
        fig = go.Figure(go.Heatmap(
            z=z, x=list(sl.MONTHS), y=[str(y) for y in table.index],
            text=cells if show_values else None, texttemplate="%{text}" if show_values else None,
            customdata=hover, hovertemplate="%{customdata}<extra></extra>", colorscale=scale,
            zmin=-limit, zmax=limit, zmid=0, showscale=False, xgap=1, ygap=1,
            textfont={"size": 9}))
        # Shared style; months on top, years from top to bottom.
        charts.base_layout(fig, hovermode="closest", height=60 + 20 * len(table))
        fig.update_layout(margin={"t": 32, "b": 8, "l": 48})
        fig.update_xaxes(side="top", linecolor=P["white"], ticks="", fixedrange=True)
        fig.update_yaxes(autorange="reversed", gridcolor=P["white"], linecolor=P["white"],
                         type="category", tickformat="", fixedrange=True, dtick=2)
        charts.show(fig, "crt-supply-chart-heatmap")
        scale_note = ("Darkest Vinho = 60 % or more below normal, darkest Verde = 60 % or more "
                      "above." if rain else "Darkest Vinho = 1.5 °C or more above normal, darkest "
                      "Verde = 1.5 °C or more below.")
        ui.source_line(["open_meteo"], f"{txt.HEAT_EXTRA} {scale_note}")


# ---------- 9. How to read this page ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_limits() -> None:
    """Three fixed limits of the page (R1-S2) and the link to all sources."""
    with ui.section(txt.LIMITS_TITLE, txt.LIMITS_TEXT, "supply-limits", boxed=False):
        st.html('<div class="crt-cards">' + "".join(
            f"<div><h3>{escape(title)}</h3><p>{escape(text)}</p></div>" for title, text in txt.LIMITS)
            + "</div>")
        if _page_exists(txt.DATA_PAGE):
            st.page_link(txt.DATA_PAGE, label=txt.DATA_LINK, icon=":material/arrow_forward:")


# ---------- Page ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def main() -> None:
    """Build the page in mockup order."""
    # Head; without price or weather data the page stops here.
    render_head()
    last_day = queries.last_price_date()
    if last_day is None or queries.weather_daily("CIV").empty:
        ui.empty_state(txt.NO_WEATHER)
        return
    # Settings, then the sections in page order.
    s = render_settings(last_day)
    render_geography(s)
    render_conditions(s)
    render_price_weather(s)
    render_season(s["country"], s["variable"])
    render_enso(s)
    render_heatmap(s)
    render_limits()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
main()
