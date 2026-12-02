"""Entrypoint of the Cocoa Price Risk Tool: frame (header, sidebar, footer) and page routing.

Streamlit reruns this whole script on every interaction, first this file and then
the active page inside it. Everything here therefore appears on every page.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import streamlit as st

from cocoa_risk import config, db, layout, state, update_ui


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
@st.cache_resource
def _prepare_database() -> bool:
    """Create missing tables once per server start (fast, never deletes data)."""
    db.init_db()
    return True


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py
st.set_page_config(
    page_title=config.APP_TITLE,
    page_icon=":material/eco:",
    layout="wide",
    # The sidebar can be opened and closed with Streamlit's arrow. "auto" starts
    # it open on wide screens and closed on phones (see style.css).
    initial_sidebar_state="auto",
)
_prepare_database()  # make sure data/cocoa.db has all tables (R2-S4)
state.init()  # shared settings (currency, period) that every page reads (R4-S7)

layout.inject_css()  # assets/style.css, once per run
layout.render_header()  # title, subtitle, colour band

pages = [
    st.Page(item["file"], title=item["title"], icon=item["icon"], default=(i == 0),
            **({"url_path": item["url_path"]} if "url_path" in item else {}))
    for i, item in enumerate(config.NAV_ITEMS)
]
# Register the pages but hide the built-in menu; our own links follow below.
pg = st.navigation(pages, position="hidden")
layout.render_sidebar_nav(pages)
# The page sits in its own container, so only the content gets side padding while
# header and footer run edge to edge (see .st-key-crt-page in assets/style.css).
with st.container(key="crt-page"):
    update_ui.render_stale_notice()  # "data is old" notice with update button (R2-S5)
    pg.run()  # the selected page

layout.render_footer()  # after the page, so it sits at the bottom
