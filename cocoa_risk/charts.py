"""One chart style for all pages (base plan 7), built on Plotly.

base_layout() gives every figure the look of the Overview chart: white
background, horizontal Areia grid, Bege axis line, Source Sans in Verde, a white
hover box with a Bege border. show() draws the figure with the same toolbar
settings everywhere. Chart titles are not drawn inside the figure; they are the
section titles above it (ui.section).

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from cocoa_risk import config

C = config.CHART_COLORS
P = config.PALETTE

# Toolbar: no Plotly logo; charts are fixed (no zoom, pan or scroll zoom), only hover
# and the image download stay (team feedback: dragging broke the period views).
CHART_CONFIG: dict = {
    "displaylogo": False,
    "responsive": True,
    "scrollZoom": False,
    "doubleClick": False,
    "modeBarButtonsToRemove": ["select2d", "lasso2d", "autoScale2d", "zoom2d", "pan2d",
                               "zoomIn2d", "zoomOut2d", "resetScale2d"],
}
# Fixed room for the axis labels (Plotly's automargin alone left them cut off).
MARGIN: dict = {"l": 64, "r": 16, "t": 16, "b": 40}
FONT: dict = {"family": '"Source Sans", sans-serif', "color": P["verde"], "size": 13}


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def _axis_style() -> tuple[dict, dict]:
    """Common x and y axis settings."""
    x = {"showgrid": False, "linecolor": C["minor"], "ticks": "outside", "tickcolor": C["minor"],
         "zeroline": False, "automargin": True, "fixedrange": True}
    y = {"gridcolor": C["grid"], "zeroline": False, "linecolor": C["minor"], "automargin": True,
         "fixedrange": True}
    return x, y


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def base_layout(fig: go.Figure, *, y_title: str = "", y_format: str = ",",
                height: int = 360, hovermode: str = "x unified") -> go.Figure:
    """Apply the shared style to a figure.

    Args:
        fig: The Plotly figure.
        y_title: Unit of the y axis, e.g. "USD/t" (R3-S6). It is written small above
            the axis (as in the mockups), not turned sideways along it.
        y_format: d3 tick format of the y axis ("," = thousands separator).
        height: Height in pixels.
        hovermode: "x unified" for time series, "closest" for heatmaps.

    Returns:
        The same figure (for chaining).
    """
    # Shared layout: size, colours, font, hover box; zoom and pan are off.
    x, y = _axis_style()
    fig.update_layout(
        height=height, autosize=True, margin=dict(MARGIN, t=MARGIN["t"] + (14 if y_title else 0)),
        paper_bgcolor=C["paper"], plot_bgcolor=C["paper"], font=FONT, showlegend=False,
        hovermode=hovermode, dragmode=False,
        hoverlabel={"bgcolor": P["white"], "bordercolor": C["minor"],
                    "font": {"color": P["vinho"], "family": FONT["family"]}},
    )
    # Axis styles, then the unit written small above the y axis.
    fig.update_xaxes(**x)
    fig.update_yaxes(**y, tickformat=y_format)
    if y_title:
        fig.add_annotation(xref="paper", yref="paper", x=0, y=1, xanchor="right", yanchor="bottom",
                           yshift=6, text=y_title, showarrow=False, font={"size": 11})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def two_panels(height_top: int, height_bottom: int) -> go.Figure:
    """Two charts under each other with one shared time axis (instead of a second y axis).

    Args:
        height_top, height_bottom: Heights of the two panels in pixels.
    """
    total = height_top + height_bottom
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        row_heights=[height_top / total, height_bottom / total])
    fig.update_layout(height=total)
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def show(fig: go.Figure, key: str) -> None:
    """Draw a figure in the full width of its container with the shared toolbar settings."""
    st.plotly_chart(fig, width="stretch", key=key, config=CHART_CONFIG, theme=None)


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def map_layout(fig: go.Figure, lon_range: tuple[float, float], lat_range: tuple[float, float],
               height: int) -> go.Figure:
    """Plain map on ordinary x/y axes (x = longitude, y = latitude), equirectangular.

    The outlines come from assets/geo and are drawn as filled lines, so the map needs
    no Plotly base map from the internet and also works offline (decision S3).
    """
    # Hidden, fixed axes in longitude/latitude, with equal scale on both.
    hidden = {"visible": False, "showgrid": False, "zeroline": False, "fixedrange": True}
    fig.update_xaxes(range=list(lon_range), constrain="domain", **hidden)
    fig.update_yaxes(range=list(lat_range), scaleanchor="x", scaleratio=1, constrain="domain",
                     **hidden)
    # Plain white map without margins, toolbar style as all other charts.
    fig.update_layout(height=height, margin={"l": 0, "r": 0, "t": 0, "b": 0},
                      paper_bgcolor=P["white"], plot_bgcolor=P["white"], font=FONT,
                      showlegend=False, dragmode=False, hovermode="closest",
                      hoverlabel={"bgcolor": P["white"], "bordercolor": C["minor"],
                                  "font": {"color": P["vinho"], "family": FONT["family"]}})
    return fig


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def phase_bands(fig: go.Figure, runs: list, rows: tuple[int, ...] = (1,)) -> go.Figure:
    """Shade El Niño (Vinho, light) and La Niña (Bege) phases behind time series.

    Args:
        fig: Figure (with subplots if rows has more than one entry).
        runs: (start, end, phase) from supply_logic.enso_phases().
        rows: Subplot rows to shade.
    """
    # One shaded band per El Niño / La Niña phase, in every panel of the figure.
    for start, end, phase in runs:
        color = C["main"] if phase == "El Niño" else C["minor"]
        opacity = 0.08 if phase == "El Niño" else 0.25
        for row in rows:
            kwargs = {"row": row, "col": 1} if len(rows) > 1 else {}
            fig.add_vrect(x0=start, x1=end, fillcolor=color, opacity=opacity, line_width=0,
                          layer="below", **kwargs)
    return fig
