"""Settings that stay the same across pages: currency and period (R4-S7, base plan 9).

Streamlit forgets a widget's value when the user switches to another page. So the
real value lives under a store key without a widget (e.g. "crt_currency"). Each
page draws its own widget with its own key, copies the stored value into it before
drawing, and writes changes back with on_change. That way a currency chosen on
Price is still selected on Procurement.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from datetime import date

import pandas as pd
import streamlit as st

# Store keys (no widget uses these keys directly).
CURRENCY: str = "crt_currency"
PERIOD: str = "crt_period"

# Default values (decision E2: USD, because the futures price and Home are in USD).
DEFAULTS: dict[str, str] = {CURRENCY: "USD", PERIOD: "5Y"}

# Period codes and how far back they reach from the newest date.
# "ALL" has no start, "CUSTOM" is handled by the page with two date fields.
PERIOD_OFFSETS: dict[str, pd.DateOffset | None] = {
    "1M": pd.DateOffset(months=1),
    "6M": pd.DateOffset(months=6),
    "1Y": pd.DateOffset(years=1),
    "3Y": pd.DateOffset(years=3),
    "5Y": pd.DateOffset(years=5),
    "10Y": pd.DateOffset(years=10),
    "ALL": None,
}
PERIOD_LABELS: dict[str, str] = {"ALL": "All", "CUSTOM": "Custom"}

_STORE_KEYS: dict[str, str] = {"currency": CURRENCY, "period": PERIOD}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_foundation.py
def init() -> None:
    """Set the default of each shared setting once per session (called in app.py)."""
    for key, value in DEFAULTS.items():
        st.session_state.setdefault(key, value)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_foundation.py
def widget_key(name: str, page: str) -> str:
    """Key of the widget that shows a shared setting on one page, e.g. "crt_price_currency_w"."""
    return f"crt_{page}_{name}_w"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_foundation.py
def value_for_page(stored: str | None, options: Sequence[str], default: str) -> str:
    """The value a page shows: the stored one if the page offers it, otherwise the page default.

    The stored value is not overwritten in that case, so another page that offers
    it still shows it.
    """
    return stored if stored in options else default


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_foundation.py
def shared_segmented(name: str, options: Sequence[str], page: str, *, label: str,
                     default: str | None = None,
                     format_func: Callable[[str], str] | None = None) -> str:
    """Draw a segmented control for a shared setting and return the chosen value.

    Args:
        name: "currency" or "period".
        options: The choices this page offers.
        page: Short page name, used in the widget key.
        label: Label shown above the control.
        default: Value used if the stored one is not offered here (default: first option).
        format_func: Optional function that turns a code into its label.

    Returns:
        The selected option (never None: clicking the selected option again keeps it).
    """
    # The stored value survives page changes; the widget key is new on every page.
    store = _STORE_KEYS[name]
    w_key = widget_key(name, page)
    fallback = default if default is not None else options[0]
    current = value_for_page(st.session_state.get(store), options, fallback)
    st.session_state[w_key] = current  # copy the stored value into the widget

    def _write_back() -> None:
        """on_change: copy the widget value into the permanent key."""
        chosen = st.session_state.get(w_key)
        if chosen is None:  # the user clicked the active option again: keep it
            st.session_state[w_key] = current
        else:
            st.session_state[store] = chosen

    # The widget itself; its choice is written back by _write_back.
    st.segmented_control(label, list(options), key=w_key, on_change=_write_back,
                         format_func=format_func or period_label, selection_mode="single")
    return st.session_state[w_key] or current


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_foundation.py
def period_label(code: str) -> str:
    """Label of a period code for the buttons: "ALL" -> "All", "5Y" -> "5Y"."""
    return PERIOD_LABELS.get(code, code)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_foundation.py
def period_range(code: str, last_date: date) -> tuple[date | None, date]:
    """Turn a period code into a start and end date; the end is always the newest date in the data.

    Args:
        code: One of PERIOD_OFFSETS ("1M", "6M", "1Y", "3Y", "5Y", "10Y", "ALL").
        last_date: Newest date in the database.

    Returns:
        (start, end). start is None for "ALL" (from the beginning).
    """
    offset = PERIOD_OFFSETS[code]
    if offset is None:
        return None, last_date
    return (pd.Timestamp(last_date) - offset).date(), last_date
