"""One number and date format for all pages (base plan 10.4).

The tested formatters of the Overview page are imported from home_logic (not
copied), so every page writes "12,565", "−6.2 %" and "18 Dec 2024" the same way.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from cocoa_risk.home_logic import fmt_chf_millions, fmt_day, fmt_int, fmt_pct

__all__ = ["fmt_chf_millions", "fmt_day", "fmt_int", "fmt_pct", "fmt_price", "fmt_month",
           "fmt_pct_abs", "price_unit"]


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def price_unit(currency: str) -> str:
    """Unit of a cocoa price: "USD" -> "USD/t"."""
    return f"{currency}/t"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def fmt_price(value: float, currency: str = "USD") -> str:
    """Price with unit: 5444.2, "USD" -> "5,444 USD/t"."""
    return f"{fmt_int(value)} {price_unit(currency)}"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def fmt_month(day: date | pd.Timestamp) -> str:
    """Month label: date(2024, 12, 1) -> "Dec 2024"."""
    return pd.Timestamp(day).strftime("%b %Y")


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_foundation.py
def fmt_pct_abs(value: float, decimals: int = 1) -> str:
    """Percentage without sign, e.g. for an absolute difference: 3.49 -> "3.5 %"."""
    return f"{abs(value):.{decimals}f} %"
