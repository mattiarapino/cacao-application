"""App frame shown on every page: CSS, header, sidebar navigation, footer.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import base64
from html import escape
from zoneinfo import ZoneInfo

import streamlit as st

from cocoa_risk import catalog, config, home_logic, queries

# Cocoa bean icon, drawn in white on the dark header.
# st.html removes inline <svg> tags when it sanitises the HTML, so the icon is
# embedded as an <img> with a data URI. alt="" because it is decoration; the
# title next to it carries the meaning.
_BEAN_ICON_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="22" height="22" '
    'fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round">'
    '<ellipse cx="12" cy="12" rx="6" ry="9"/><path d="M12 3v18"/></svg>'
)
_BEAN_ICON_IMG = (
    '<img alt="" class="crt-header__bean" src="data:image/svg+xml;base64,'
    + base64.b64encode(_BEAN_ICON_SVG.encode("utf-8")).decode("ascii")
    + '">'
)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def inject_css() -> None:
    """Load assets/style.css and add it to the page.

    The path comes from config.CSS_FILE (based on the project folder), so the app
    also finds the file when it is started from another working directory.
    """
    css = config.CSS_FILE.read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def data_as_of() -> str:
    """Date of the last successful data update in local time, e.g. "24 Nov 2026" (R2-S5)."""
    last = queries.freshness()["last_update"]
    if last is None:
        return "no data yet"
    return home_logic.fmt_day(last.astimezone(ZoneInfo(config.LOCAL_TZ)).date())


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def render_header() -> None:
    """Render the dark header bar: bean icon, app title, subtitle and "Data as of" date.

    The header sits in a container with the key "crt-header-wrap". Its class
    "st-key-crt-header-wrap" makes the container sticky on wide screens (see
    style.css), so the header stays at the top while the page scrolls.
    """
    # Fixed header bar: icon, app title, subtitle and date of the newest data.
    with st.container(key="crt-header-wrap"):
        st.html(
            f"""
        <header class="crt-header">
          <div class="crt-header__bar">
            <span class="crt-header__icon">{_BEAN_ICON_IMG}</span>
            <div class="crt-header__text">
              <p class="crt-header__title">{escape(config.APP_TITLE)}</p>
              <p class="crt-header__subtitle">{escape(config.APP_SUBTITLE)}</p>
            </div>
            <p class="crt-header__asof">Data as of {escape(data_as_of())}</p>
          </div>
        </header>
        """
        )


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def render_sidebar_nav(pages: list[st.Page]) -> None:
    """Render our own navigation links in the sidebar, one per registered page.

    The built-in menu is hidden (st.navigation with position="hidden") because
    Streamlit does not show it while there is only one page. With page_link,
    "Home" is visible from the start, and Streamlit highlights the active page.

    Args:
        pages: The pages registered with st.navigation, in menu order.
    """
    with st.sidebar:
        for page in pages:
            st.page_link(page, label=page.title, icon=page.icon)


FOOTER_LINK_LABEL: str = "Not investment advice · Limits & sources"
FOOTER_LINK_PAGE: str = "views/data.py"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def footer_providers() -> str:
    """All data providers from the catalog, e.g. "Data: Yahoo Finance, FRED, ..." (R1-S3)."""
    return "Data: " + ", ".join(catalog.PROVIDER_NAMES.values())


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
def render_footer() -> None:
    """Render the footer: link to the limits and sources (R1-S2) and the data providers (R1-S3).

    The link uses st.page_link, so the session (and the chosen settings) stays when
    it is followed. Like the header, the footer sits in a keyed container
    ("crt-footer-wrap") that style.css makes sticky on wide screens.
    """
    with st.container(key="crt-footer-wrap"):
        with st.container(key="crt-footer", horizontal=True, horizontal_alignment="distribute",
                          vertical_alignment="center", gap="small"):
            st.page_link(FOOTER_LINK_PAGE, label=FOOTER_LINK_LABEL,
                         query_params={"jump": "limits"})  # Data page scrolls to the limits
            st.html(f'<p class="crt-footer__providers">{escape(footer_providers())}</p>',
                    width="content")
