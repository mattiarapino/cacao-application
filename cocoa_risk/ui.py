"""Shared building blocks of all pages (base plan 6): head, settings bar, key figures,
sections, notes, source lines, empty states and an error guard.

Every new page is built only from these pieces, so all pages look the same and
the styling lives in one place (assets/style.css, classes starting with "crt-").
Texts are escaped with html.escape before they go into st.html.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import functools
import logging
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from html import escape
from typing import Any

import streamlit as st

from cocoa_risk import references

log = logging.getLogger(__name__)

SECTION_ERROR: str = ("This part of the page could not be shown. The rest of the page still "
                      "works; try another setting or update the data.")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
@dataclass(frozen=True)
class Metric:
    """One key-figure card (R3-S7): label, big value and a small note (date or source)."""

    label: str
    value: str
    note: str = ""


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def page_head(kicker: str, title: str, text: str) -> None:
    """Page head: small kicker line (page name), title and one explaining sentence (R1, R3-S8)."""
    st.html(f'<div class="crt-head"><span class="crt-kick">{escape(kicker)}</span>'
            f'<h1>{escape(title)}</h1><p class="crt-sub">{escape(text)}</p></div>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
@contextmanager
def settings_bar(key: str) -> Iterator[None]:
    """Areia bar "Settings for this page" directly under the head, its controls in one row.

    On laptops and bigger screens the bar stays under the header while the page
    scrolls (style.css).

    Args:
        key: Short page name, e.g. "price"; container keys become "crt-setbar-price"
            and "crt-setrow-price" (styled in style.css).
    """
    with st.container(key=f"crt-setbar-{key}"):
        st.html('<p class="crt-settings__title">Settings for this page</p>')
        with st.container(horizontal=True, gap="medium", key=f"crt-setrow-{key}"):
            yield


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def step_row(steps: Sequence[tuple[str, str, str]]) -> None:
    """Row of numbered steps under the page head; each one links to its section on the page.

    Args:
        steps: (anchor id, title, subtitle) per step, e.g. ("crt-proc-scenario",
            "Scenario", "What if the price moves?").
    """
    items = "".join(
        f'<a class="crt-step" href="#{escape(a)}"><span class="crt-step__no">{i:02d}</span>'
        f'<b>{escape(title)}</b><span>{escape(sub)}</span></a>'
        for i, (a, title, sub) in enumerate(steps, start=1))
    st.html(f'<nav class="crt-steps" aria-label="Steps of this page">{items}</nav>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def anchor(anchor_id: str) -> None:
    """Invisible jump target for a step link (see step_row)."""
    st.html(f'<span id="{escape(anchor_id)}" class="crt-anchor"></span>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def metric_row(metrics: Sequence[Metric], key: str) -> None:
    """3 to 4 key-figure cards side by side (stacked on phones).

    Args:
        metrics: The cards, left to right.
        key: Short unique name of the row, e.g. "price"; container keys become
            "crt-kpis-price" and "crt-metric-price-0" ...
    """
    with st.container(key=f"crt-kpis-{key}"):
        cols = st.columns(len(metrics), gap="small")
        for i, (col, m) in enumerate(zip(cols, metrics)):
            with col, st.container(key=f"crt-metric-{key}-{i}", height="stretch"):
                st.html(f'<span class="crt-metric__label">{escape(m.label)}</span>'
                        f'<span class="crt-metric__value">{escape(m.value)}</span>'
                        f'<span class="crt-metric__note">{escape(m.note)}</span>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def section_title(title: str, text: str) -> None:
    """Section title (h2) with one short explaining sentence below it (R3-S8)."""
    st.html(f'<h2 class="crt-h2">{escape(title)}</h2>'
            f'<p class="crt-intro crt-section__text">{escape(text).replace(chr(10), "<br>")}</p>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
@contextmanager
def section(title: str, text: str, key: str, boxed: bool = True) -> Iterator[None]:
    """A page section: title, explaining sentence and the content in a framed box.

    Args:
        title: Section title.
        text: One short sentence that explains what the section shows.
        key: Short unique name, e.g. "price-vol"; container keys become
            "crt-sec-price-vol" and "crt-box-price-vol" (styled in style.css).
        boxed: True draws the content in a box with a thin Bege border.
    """
    with st.container(key=f"crt-sec-{key}"):
        section_title(title, text)
        if boxed:
            with st.container(key=f"crt-box-{key}"):
                yield
        else:
            yield


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def limit_note(text: str) -> None:
    """Small note on a limit of the data, right under the chart it is about (R1-S2)."""
    st.html(f'<p class="crt-limit">{escape(text)}</p>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def source_line(keys: Sequence[str], extra: str = "", label: str | None = None) -> None:
    """Source line under a chart: short APA citations from references.py plus an explanation.

    Args:
        keys: Keys in references.REFERENCES, in the order they should appear.
        extra: Optional sentence after the citations (what was calculated, how).
        label: "Source" or "Sources"; chosen from the number of keys if not given.
    """
    st.html(f'<p class="crt-source">{escape(source_text(keys, extra, label))}</p>')


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def source_text(keys: Sequence[str], extra: str = "", label: str | None = None) -> str:
    """Text of a source line (see source_line), without HTML."""
    word = label or ("Sources" if len(keys) > 1 else "Source")
    text = f"{word}: " + "; ".join(references.short(k) for k in keys) + "."
    return f"{text} {extra}".strip()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def empty_state(text: str) -> None:
    """Calm notice with a clear next step instead of an empty chart or an error (R4-S1)."""
    st.info(text, icon=":material/info:")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def safe_section(func: Callable[..., Any]) -> Callable[..., Any]:
    """Decorator: an unexpected error in one section shows a short message instead of a traceback.

    Streamlit's own control flow (st.rerun, st.stop) is not caught, because it uses
    BaseException, not Exception.
    """
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Run the section; on any error log it and show a short message instead."""
        # Run the section as usual.
        try:
            return func(*args, **kwargs)
        # Any error: log it for the developer, show one short line to the user.
        except Exception:  # noqa: BLE001 - every section error is shown, the page goes on
            log.exception("Section %s failed", func.__name__)
            st.error(SECTION_ERROR, icon=":material/error:")
            return None
    return wrapper
