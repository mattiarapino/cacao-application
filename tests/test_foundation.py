"""Unit tests for the shared building blocks.

Covers state.py, formatting.py, ui.py, references.py and facts.py.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from datetime import date

import pytest

from cocoa_risk import facts, formatting as fmt, references, state, ui


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_period_range():
    """period_range turns 1M ... All into the right start and end dates."""
    last = date(2026, 11, 24)
    assert state.period_range("1M", last) == (date(2026, 10, 24), last)
    assert state.period_range("6M", last) == (date(2026, 5, 24), last)
    assert state.period_range("1Y", last) == (date(2025, 11, 24), last)
    assert state.period_range("5Y", last) == (date(2021, 11, 24), last)
    assert state.period_range("ALL", last) == (None, last)
    with pytest.raises(KeyError):
        state.period_range("2W", last)


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_value_for_page_keeps_store_untouched():
    """Value for page keeps store untouched."""
    assert state.value_for_page("1Y", ["1M", "1Y"], "1M") == "1Y"
    assert state.value_for_page("10Y", ["1M", "1Y"], "1M") == "1M"  # not offered here
    assert state.value_for_page(None, ["USD", "CHF"], "USD") == "USD"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_defaults_and_keys():
    """Shared settings have their defaults and one widget key per page."""
    assert state.DEFAULTS == {"crt_currency": "USD", "crt_period": "5Y"}  # decision E2
    assert state.widget_key("currency", "price") == "crt_price_currency_w"
    assert state.period_label("ALL") == "All" and state.period_label("5Y") == "5Y"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_formatting():
    """Number, percent, price and date formats of the app."""
    assert fmt.fmt_price(5444.2) == "5,444 USD/t"
    assert fmt.fmt_price(6730, "CHF") == "6,730 CHF/t"
    assert fmt.fmt_month(date(2024, 12, 18)) == "Dec 2024"
    assert fmt.fmt_pct(-6.21) == "−6.2 %"
    assert fmt.fmt_pct_abs(-3.49) == "3.5 %"
    assert fmt.fmt_day(date(2026, 11, 24)) == "24 Nov 2026"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_source_text_uses_central_references():
    """Source text uses central references."""
    assert ui.source_text(["yahoo_ccf"]) == "Source: Yahoo Finance (2026c)."
    assert ui.source_text(["yahoo_ccf", "imf_cocoa"], "Monthly means.") == (
        "Sources: Yahoo Finance (2026c); International Monetary Fund (2026a). Monthly means.")
    with pytest.raises(KeyError):
        ui.source_text(["unknown"])


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_references_are_alphabetical_and_unique():
    """References are alphabetical and unique."""
    fulls = [r.full.replace("(n.d.)", "(0000)") for r in references.REFERENCES]  # n.d. first
    assert fulls == sorted(fulls, key=str.lower)
    assert len(references.BY_KEY) == len(references.REFERENCES)
    for r in references.REFERENCES:
        assert r.full.startswith(r.author.split(" et al.")[0].split(",")[0])
        assert f"({r.year}" in r.full


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_facts_point_to_references():
    """Facts point to references."""
    for fact in (facts.HARVEST_DROP_CIV_GHA, facts.CIV_ARRIVALS_2016_17, facts.CIV_FARMGATE_2024_25,
                 facts.LINDT_PRICE_H1_2026, facts.LINDT_VOLUME_H1_2026):
        assert fact.source in references.BY_KEY
