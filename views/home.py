"""Overview page (Home), built after mockup V37.

The page makes the case for the app (R1) with real data: the price history since
2000, what bad timing costs in Swiss francs, the problem and our solution, and the
latest market values. Every number comes from the database through
cocoa_risk/queries.py and is computed in cocoa_risk/home_logic.py, so it is always
the newest state after "Update data". Fixed texts live in cocoa_risk/content.py.

Layout: one function per section, called at the bottom in page order. Custom HTML
(st.html) is used for pure display; Streamlit widgets for everything interactive.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import base64
from pathlib import Path
from html import escape
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_risk import charts, config, content, queries
from cocoa_risk import home_logic as hl

COLORS = config.PALETTE
IMG_DIR = config.ASSETS_DIR / "img"
QTY_KEY = "crt-qty"          # number field "Quantity in tonnes"
PICK_KEY = "crt-qty-pick"    # quick-pick buttons 1,000 / 10,000 / 50,000


# ---------- Helpers ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _img(file: str, alt: str, css_class: str = "") -> str:
    """An SVG file from assets/img as <img> tag (st.html removes inline <svg>)."""
    data = base64.b64encode((IMG_DIR / file).read_bytes()).decode("ascii")
    return f'<img class="{css_class}" alt="{escape(alt)}" src="data:image/svg+xml;base64,{data}">'


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _page_exists(page: str) -> bool:
    """True if the page file is registered in the navigation (config.NAV_ITEMS)."""
    return any(item["file"] == page for item in config.NAV_ITEMS)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _page_link(page: str, label: str) -> None:
    """Link to another page, or a quiet "page coming soon" note while it does not exist yet."""
    if _page_exists(page):
        st.page_link(page, label=label)
    else:
        st.html(f'<p class="crt-soon">{escape(label)}: {content.COMING_SOON}</p>')


# ---------- 1. Title area ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_hero() -> None:
    """Title, core sentence, cocoa pod picture and the three cards problem / offer / users (R1-S1)."""
    # Three cards (problem, offer, audience) from content.TRIO.
    cards = "".join(
        f'<div class="crt-trio__card"><div class="crt-trio__head">'
        f'<span>{escape(card["label"])}</span><span class="crt-trio__num">0{i}</span></div>'
        f'<h3>{escape(card["title"])}</h3><p>{card["text"]}</p></div>'
        for i, card in enumerate(content.TRIO, start=1)
    )
    # Title, intro text and cocoa pod drawing, with the cards underneath.
    st.html(
        f"""
        <section class="crt-hero">
          <div class="crt-stage">
            <div>
              <span class="crt-kick">{escape(content.HERO_KICKER)}</span>
              <h1>{escape(content.HERO_TITLE)}</h1>
              <p class="crt-sub">{escape(content.HERO_TEXT)}</p>
            </div>
            <div class="crt-visual">{_img("cocoa_pod.svg", content.HERO_IMAGE_ALT, "crt-art")}</div>
          </div>
          <div class="crt-trio">{cards}</div>
        </section>
        """
    )


# ---------- 2. Price since 2000 ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _price_figure(prices: pd.DataFrame, timing: dict | None) -> go.Figure:
    """Daily closes since 2000 as a plain line, plus the two months of the timing example."""
    # Daily close since 2000 as one line.
    fig = go.Figure(go.Scatter(
        x=prices["date"], y=prices["close"], mode="lines", name="Daily close",
        line={"color": COLORS["vinho"], "width": 1.6},
        hovertemplate="%{x|%d %b %Y}<br><b>%{y:,.0f} USD/t</b><extra></extra>",
    ))
    if timing is not None:
        # The two months of the timing example as points, labelled with an arrow,
        # so the labels never sit on top of the price line.
        for month, usd, color, ax, ay in (
            (content.TIMING_EARLY, timing["usd_early"], COLORS["bege"], 0, 44),
            (content.TIMING_LATE, timing["usd_late"], COLORS["vinho"], -110, -34),
        ):
            when = pd.Timestamp(month + "-15")
            label = f"{when:%b %Y} avg: {hl.fmt_int(usd)}"
            fig.add_trace(go.Scatter(
                x=[when], y=[usd], mode="markers", name=label,
                marker={"color": color, "size": 12, "line": {"color": COLORS["white"], "width": 2}},
                hovertemplate=f"{label} USD/t (monthly average)<extra></extra>",
            ))
            fig.add_annotation(x=when, y=usd, text=f"<b>{label}</b>", ax=ax, ay=ay,
                               showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor=COLORS["bege"],
                               font={"color": COLORS["vinho"], "size": 13},
                               bgcolor=COLORS["white"], borderpad=2)
    # Shared look; zoom and pan are off, the y axis starts at 0.
    fig.update_layout(
        autosize=True, hovermode="closest", dragmode=False, showlegend=False,
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        paper_bgcolor=COLORS["white"], plot_bgcolor=COLORS["white"],
        font={"family": '"Source Sans", sans-serif', "color": COLORS["verde"], "size": 13},
        hoverlabel={"bgcolor": COLORS["white"], "bordercolor": COLORS["bege"],
                    "font": {"color": COLORS["vinho"]}},
        xaxis={"showgrid": False, "linecolor": COLORS["bege"], "ticks": "outside",
               "tickcolor": COLORS["bege"], "fixedrange": True},
        yaxis={"gridcolor": COLORS["areia"], "zeroline": False, "tickformat": ",", "fixedrange": True,
               "range": [0, float(prices["close"].max()) * 1.15]},
    )
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_price_chart(prices: pd.DataFrame, timing: dict | None) -> None:
    """Price history since 2000 with a sentence computed from the data (R1, R3)."""
    with st.container(key="crt-price"):
        # Title, then a sentence computed from the data (calm years, peak, last close).
        st.html(f'<h2 class="crt-h2">{escape(content.PRICE_TITLE)}</h2>'
                f'<p class="crt-small">{escape(content.PRICE_SUBTITLE)}</p>')
        story = hl.price_story(prices, content.CALM_FROM, content.CALM_TO)
        if story is None:
            st.info(content.NO_PRICE_DATA, icon=":material/info:")
            return
        if story["calm_low"] is not None:
            st.html('<p class="crt-intro">' + escape(content.PRICE_STORY.format(
                calm_from=content.CALM_FROM, calm_to=content.CALM_TO,
                calm_low=hl.fmt_int(hl.round_to(story["calm_low"], 100)),
                calm_high=hl.fmt_int(hl.round_to(story["calm_high"], 100)),
                peak=hl.fmt_int(story["peak"]), peak_date=hl.fmt_day(story["peak_date"]),
                last=hl.fmt_int(story["last"]), last_date=hl.fmt_day(story["last_date"]),
            )) + "</p>")
        # The chart itself and its source.
        with st.container(key="crt-chart-box"):
            st.plotly_chart(_price_figure(prices, timing), width="stretch", height="stretch",
                            key="crt-price-chart",
                            config=charts.CHART_CONFIG)
        st.html(f'<p class="crt-small">{escape(content.PRICE_SOURCE)}</p>')


# ---------- 3. What timing costs ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _pick_changed() -> None:
    """A quick-pick button was pressed: copy its value into the number field."""
    if st.session_state[PICK_KEY] is not None:
        st.session_state[QTY_KEY] = st.session_state[PICK_KEY]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _qty_changed() -> None:
    """A number was typed: highlight the matching quick pick, or none."""
    qty = st.session_state[QTY_KEY]
    st.session_state[PICK_KEY] = qty if qty in content.QUANTITY_PICKS else None


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _timing_html(t: dict, tonnes: int) -> str:
    """The two bars, the legend and the result sentence of the timing box."""
    # Labels of the two months and one block per unit of the price factor.
    early, late = hl.month_label(content.TIMING_EARLY), hl.month_label(content.TIMING_LATE)
    widths = hl.block_widths(t["factor"]) if tonnes > 0 else []
    blocks = lambda ws: "".join(  # noqa: E731
        f'<i class="{"crt-base" if i == 0 else ""}" style="width:calc({w:.3f}% - 3px)"></i>'
        for i, w in enumerate(ws))
    # Result sentence and the HTML of the block chart.
    result = content.TIMING_RESULT.format(
        tonnes=hl.fmt_int(tonnes), early=early, late=late, factor=f"{t['factor']:.1f}",
        extra=hl.fmt_chf_millions(t["extra_chf"]))
    return f"""
    <div class="crt-bars" aria-live="polite">
      <div class="crt-bar"><span class="crt-bar__label">{early}<small>{hl.fmt_int(t["usd_early"])} USD/t</small></span>
        <div class="crt-bar__track">{blocks(widths[:1])}</div><b>{hl.fmt_chf_millions(t["chf_early"])}</b></div>
      <div class="crt-bar"><span class="crt-bar__label">{late}<small>{hl.fmt_int(t["usd_late"])} USD/t</small></span>
        <div class="crt-bar__track">{blocks(widths)}</div><b>{hl.fmt_chf_millions(t["chf_late"])}</b></div>
    </div>
    <div class="crt-legend"><span><i class="crt-swatch crt-base"></i>{escape(content.LEGEND_BASE.format(early=early))}</span>
      <span><i class="crt-swatch"></i>{escape(content.LEGEND_EXTRA)}</span></div>
    <div class="crt-result"><b>×{t["factor"]:.1f}</b><p>{result}</p></div>
    <p class="crt-small" style="margin-top:12px">{escape(content.TIMING_NOTE)}</p>
    """


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
@st.fragment
def render_timing(prices: pd.DataFrame, chf_per_usd: pd.Series) -> None:
    """Same quantity bought in two months, in CHF; the quantity is the user's input (R1, R4).

    A fragment: changing the quantity reruns only this box, not the whole page.
    """
    # Quantity input with quick picks; both start at the default quantity.
    st.session_state.setdefault(QTY_KEY, content.QUANTITY_DEFAULT)
    st.session_state.setdefault(PICK_KEY, content.QUANTITY_DEFAULT)
    with st.container(key="crt-timing"):
        text_col, input_col = st.columns([3, 2], gap="large")
        text_col.html(f'<h2 class="crt-h2">{escape(content.TIMING_TITLE)}</h2>'
                      f'<p class="crt-intro" style="margin-top:4px">{escape(content.TIMING_TEXT)}</p>')
        with input_col:
            st.number_input(content.QUANTITY_LABEL, min_value=0, max_value=content.QUANTITY_MAX,
                            step=1_000, key=QTY_KEY, on_change=_qty_changed)
            st.segmented_control(content.QUANTITY_PICKS_LABEL, content.QUANTITY_PICKS,
                                 format_func=hl.fmt_int, key=PICK_KEY, on_change=_pick_changed,
                                 label_visibility="collapsed")
        # Cost of the chosen tonnes in both months; no data or 0 t give a short note.
        tonnes = int(st.session_state[QTY_KEY] or 0)
        t = hl.timing_cost(prices, chf_per_usd, tonnes, content.TIMING_EARLY, content.TIMING_LATE)
        if t is None:
            st.info(content.NO_TIMING_DATA, icon=":material/info:")
            return
        if tonnes == 0:
            st.info(content.ZERO_QUANTITY, icon=":material/info:")
            return
        st.html(_timing_html(t, tonnes))


# ---------- 4. Problem and solution ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _solution_link(point: dict[str, str]) -> str:
    """Link to the page of a solution point, or a quiet "page coming soon" note.

    A plain HTML link is used (not st.page_link), so the link sits inside the grid
    cell and the rows of both columns stay aligned. Streamlit gives every page the
    file name as its address, e.g. views/price.py -> /price.
    """
    if _page_exists(point["page"]):
        address = Path(point["page"]).stem
        return f'<a href="./{address}" target="_self">{escape(point["link"])} →</a>'
    return f'<span class="crt-soon">{escape(point["link"])}: {content.COMING_SOON}</span>'


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_problem_solution(timing: dict | None) -> None:
    """Left: the problem in three numbers with sources. Right: what the app does, with links.

    Both columns are one CSS grid (see .crt-ps in style.css): the cells are written
    row by row, left then right, so each row has the same height on both sides and
    the thin lines between the points line up.
    """
    # Problem rows: timing example from the data, then the fixed facts.
    problems = []
    if timing is not None:
        text = content.PROBLEM_PRICE_TEXT.format(
            early=hl.month_label(content.TIMING_EARLY), late=hl.month_label(content.TIMING_LATE),
            usd_early=hl.fmt_int(hl.round_to(timing["usd_early"], 100)),
            usd_late=hl.fmt_int(hl.round_to(timing["usd_late"], 100)))
        problems.append((escape(f"×{timing['factor']:.0f}"), content.PROBLEM_PRICE_LEAD, escape(text)))
    problems += [(escape(f["figure"]), f["lead"], f["text"]) for f in content.PROBLEM_FACTS]
    # Solution rows from content.SOLUTIONS, each with a link to its page.
    problem_rows = [
        f'<div class="crt-row"><span class="crt-figure">{fig}</span>'
        f'<p><strong>{escape(lead)}</strong> {text}</p></div>' for fig, lead, text in problems]
    solution_rows = [
        f'<div class="crt-row"><span class="crt-icon">{_img(p["icon"], "")}</span>'
        f'<p><strong>{escape(p["lead"])}</strong> {escape(p["text"])}{_solution_link(p)}</p></div>'
        for p in content.SOLUTION_POINTS]
    # Pad both lists to the same length, so the grid always has matching rows.
    rows = max(len(problem_rows), len(solution_rows))
    problem_rows += [""] * (rows - len(problem_rows))
    solution_rows += [""] * (rows - len(solution_rows))

    # Two-column grid: headings, one problem and one solution per row, sources at the foot.
    cells = [
        f'<div class="crt-ps__cell crt-ps__l crt-ps__head"><p class="crt-eyebrow">{escape(content.PROBLEM_LABEL)}</p>'
        f'<h3 class="crt-col-title">{escape(content.PROBLEM_TITLE)}</h3></div>',
        f'<div class="crt-ps__cell crt-ps__r crt-ps__head"><p class="crt-eyebrow">{escape(content.SOLUTION_LABEL)}</p>'
        f'<h3 class="crt-col-title">{escape(content.SOLUTION_TITLE)}</h3></div>',
    ]
    for left, right in zip(problem_rows, solution_rows):
        cells.append(f'<div class="crt-ps__cell crt-ps__l">{left}</div>')
        cells.append(f'<div class="crt-ps__cell crt-ps__r">{right}</div>')
    cells.append(f'<div class="crt-ps__cell crt-ps__l crt-ps__foot">'
                 f'<p class="crt-small">{content.PROBLEM_SOURCES}</p></div>')
    cells.append('<div class="crt-ps__cell crt-ps__r crt-ps__foot"></div>')
    with st.container(key="crt-ps"):
        st.html(f'<section class="crt-ps">{"".join(cells)}</section>')


# ---------- 5. The market today ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _metric(key: str, label: str, value: str, note: str, extra: str = "",
            value_class: str = "", page: str = "", link: str = "") -> None:
    """One key-figure card (R3-S7), optionally with a link to its page at the bottom."""
    with st.container(key=key, height="stretch"):
        st.html(f'<span class="crt-metric__label">{escape(label)}</span>'
                f'<span class="crt-metric__value {value_class}">{escape(value)}</span>'
                f'<span class="crt-metric__note">{escape(note)}</span>{extra}')
        if page and _page_exists(page):  # plain link, so it sits inside the card
            st.html(f'<a class="crt-cardlink" href="./{Path(page).stem}" target="_self">'
                    f'{escape(link)} →</a>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_market_today() -> None:
    """Latest price, rain in both growing countries and El Niño, straight from the database (R2, R3-S7)."""
    with st.container(key="crt-market"):
        _market_cards()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def _market_cards() -> None:
    """Title, intro and the four key-figure cards of "The market today"."""
    # Title and intro, then four key figures in one row.
    st.html(f'<h2 class="crt-h2">{escape(content.MARKET_TITLE)}</h2>'
            f'<p class="crt-intro" style="margin-top:4px">{escape(content.MARKET_TEXT)}</p>')
    k = queries.kpis()
    cols = st.columns(4, gap="small")
    # 1. Last cocoa price with its change over one month.
    with cols[0]:
        if "price" in k:
            change = k.get("change_1m_pct")
            note = f"{hl.fmt_pct(change)} in 1 month" if change is not None else hl.fmt_day(k["price_date"])
            _metric("crt-metric-price", content.MARKET_PRICE_LABEL, f"{hl.fmt_int(k['price'])} USD/t", note,
                    page=content.PRICE_PAGE, link=content.PRICE_LINK)
        else:
            _metric("crt-metric-price", content.MARKET_PRICE_LABEL, "–", content.MARKET_NO_DATA)
    # 2.-3. Rain vs. normal per country, with a 12-month sparkline.
    one_year_ago = (pd.Timestamp.today() - pd.DateOffset(months=13)).date()
    for col, code in zip(cols[1:3], queries.COUNTRIES):
        label = content.MARKET_RAIN_LABEL.format(country=queries.COUNTRIES[code])
        with col:
            if code in k.get("rain_anomaly", {}):
                points = hl.monthly_anomalies(queries.weather(code, "rain", start=one_year_ago))
                spark = hl.sparkline_img(points, COLORS["verde"], COLORS["bege"], content.MARKET_SPARK_ALT)
                _metric(f"crt-metric-rain-{code}", label, hl.fmt_pct(k["rain_anomaly"][code], 0),
                        content.MARKET_RAIN_NOTE, spark, "crt-weather",
                        page=content.SUPPLY_PAGE, link=content.SUPPLY_LINK)
            else:
                _metric(f"crt-metric-rain-{code}", label, "–", content.MARKET_NO_DATA)
    # 4. El Niño index with season and phase.
    with cols[3]:
        if "roni" in k:
            _metric("crt-metric-enso", content.MARKET_ENSO_LABEL, f"{k['roni']:+.2f}".replace("-", "−"),
                    f"{k['roni_phase']} · {hl.season_label(k['roni_month'])}",
                    page=content.SUPPLY_PAGE, link=content.SUPPLY_LINK)
        else:
            _metric("crt-metric-enso", content.MARKET_ENSO_LABEL, "–", content.MARKET_NO_DATA)


# ---------- 6. Closing and sources ----------
# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_close() -> None:
    """Closing statement with two next steps and the limits of the app (R1-S2)."""
    # Closing statement, links to two pages and the limits of the app.
    with st.container(key="crt-close"):
        st.html(f'<h2 class="crt-close-title">{content.CLOSE_TITLE}</h2>'
                f'<p class="crt-close-text">{escape(content.CLOSE_TEXT)}</p>')
        with st.container(horizontal=True, gap="small"):
            for i, link in enumerate(content.CLOSE_LINKS):
                with st.container(key=f"crt-close-link-{i}", width="content"):
                    if _page_exists(link["page"]):
                        st.page_link(link["page"], label=link["label"])
                    else:
                        st.html(f'<p class="crt-cta-soon">{escape(link["label"])} · {content.COMING_SOON}</p>')
        st.html(f'<p class="crt-fine">{escape(content.LIMITS)}</p>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
def render_sources() -> None:
    """All sources in APA 7 style, alphabetical (R1-S3), with the date of the last update."""
    # Retrieval date of the sources = date of the last update (APA 7).
    last = queries.freshness()["last_update"]
    if last is None:
        retrieved = "—"
    else:
        local = last.astimezone(ZoneInfo(config.LOCAL_TZ))
        retrieved = f"{local:%B} {local.day}, {local.year}"  # APA 7: "November 24, 2026"
    # All sources in one expander, with a link to the Data page.
    with st.container(key="crt-sources"), st.expander(content.SOURCES_TITLE):
        st.markdown("\n".join(f"- {s.format(retrieved=retrieved)}" for s in content.SOURCES))
        _page_link(content.DATA_PAGE, content.DATA_PAGE_LINK)


# ---------- Page ----------
prices = queries.price()
chf_per_usd = queries.fx_chf_per_usd()
timing_example = hl.timing_cost(prices, chf_per_usd, 1, content.TIMING_EARLY, content.TIMING_LATE)

# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py, test_e2e.py and in the browser
render_hero()
render_price_chart(prices, timing_example)
render_timing(prices, chf_per_usd)
render_problem_solution(timing_example)
render_market_today()
render_close()
render_sources()
