"""Update button and "data is old" notice (R2-S5): the parts of the update that show in the app.

The update itself is in cocoa_risk/update.py. This module only shows its progress
and results with Streamlit elements, so it can be used on the Data page and in the
notice under the header.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from cocoa_risk import queries, update

STATUS_ICON = {"ok": "✅", "offline": "📡", "error": "⚠️"}
RESULTS_KEY = "crt_last_update_results"  # session_state key for the last results
TIME_KEY = "crt_last_update_time"        # session_state key for when they were produced


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def run_update() -> list[update.UpdateResult]:
    """Run the update with a progress bar and one line per source.

    API calls only happen here, i.e. only after a click (Streamlit reruns the page
    script on every interaction, so nothing else may call an API).
    """
    # Status box with a progress bar that the update moves forward.
    with st.status("Updating data …", expanded=True) as box:
        bar = st.progress(0.0)

        def show(done: int, total: int, result: update.UpdateResult) -> None:
            """Progress callback for update.update_all: move the bar, print one line."""
            bar.progress(done / total, text=f"{done} of {total}: {result.name}")
            st.write(f"{STATUS_ICON[result.status]} {result.name}: {result.message}")

        # Run the update, then empty the cache so every page reads the new data.
        results = update.update_all(progress=show)
        queries.clear_cache()  # pages must read the new data, not cached old results
        # Summary label of the box: all fine, nothing new, all failed or partly failed.
        failed = [r for r in results if r.status != "ok"]
        new_rows = sum(r.rows_added for r in results)
        if not failed and new_rows == 0:
            box.update(label=f"All {len(results)} sources already up to date", state="complete",
                       expanded=False)
        elif not failed:
            box.update(label=f"All {len(results)} sources updated ({new_rows:,} new rows)".replace(",", "'"),
                       state="complete", expanded=False)
        elif len(failed) == len(results):
            box.update(label="No source could be updated. Is the internet connection on? "
                             "The app keeps working with the stored data.", state="error")
        else:
            box.update(label=f"{len(results) - len(failed)} of {len(results)} sources updated, "
                             f"{len(failed)} failed (stored data is still used)", state="error")
    # Keep the results and the time for the Data page.
    st.session_state[RESULTS_KEY] = results
    st.session_state[TIME_KEY] = datetime.now().astimezone().strftime("%d.%m.%Y %H:%M")
    return results


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def results_table(results: list[update.UpdateResult]) -> pd.DataFrame:
    """The results of an update run as a small table for the Data page."""
    return pd.DataFrame([{"Source": r.name, "Status": f"{STATUS_ICON[r.status]} {r.status}",
                          "New rows": r.rows_added, "Message": r.message} for r in results])


# GenAI: generated (Claude) from team spec; team-reviewed; checked by the team
def render_stale_notice() -> None:
    """Under the header: if the data is older than 1 day, say so and offer an update (U1).

    Reads only the update log (fast, no internet). The app always starts with the
    stored data; nobody has to wait for an API.
    """
    # Show the notice only when the data is older than one day.
    info = queries.freshness()
    if not info["is_stale"]:
        return
    with st.container(key="crt-stale-notice"):
        text_col, button_col = st.columns([4, 1], vertical_alignment="center")
        # Message on the left, "Update now" on the right.
        if info["last_update"] is None:
            text_col.warning("The data has not been loaded yet.", icon=":material/history:")
        else:
            when = info["last_update"].astimezone().strftime("%d.%m.%Y")
            days = info["age_days"]
            text_col.warning(f"Data as of {when}, {days} day{'s' if days != 1 else ''} old.",
                             icon=":material/history:")
        if button_col.button("Update now", key="crt-stale-update", icon=":material/refresh:"):
            run_update()
            st.rerun()  # show the page again with the new data and without the notice
