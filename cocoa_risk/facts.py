"""Fixed facts of the app, each written down exactly once (base plan 10.1).

Everything that can be computed from the data is computed live. Facts that come
from reports (harvests, company results) cannot, so they live here with their
period and source. Pages put them into their sentences only through these
entries, and a test checks that the Overview page states the same numbers.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from dataclasses import dataclass


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_consistency.py + test_foundation.py
@dataclass(frozen=True)
class Fact:
    """One fixed number.

    Attributes:
        value: The number, e.g. -27.0.
        text: How it is written in sentences, e.g. "27 %".
        period: What period it describes, e.g. "2023/24".
        source: Key in references.REFERENCES.
        where: Where in the source the number is found.
    """

    value: float
    text: str
    period: str
    source: str
    where: str


# Production of cocoa beans in thousand tonnes (ICCO Quarterly Bulletin of Cocoa
# Statistics, Vol. 51, No. 2, 30 May 2025, table "Production of cocoa beans";
# checked on 26.11.2026). The bulletin labels the 2022/23 column "Estimates".
# All shares and changes on the pages are calculated from these tonnes
# (supply_logic.share), so no rounded percentage is written down twice.
# GenAI: generated (Claude); figures checked by the team against the cited sources
ICCO_PRODUCTION: dict[str, dict[str, int]] = {
    "2022/23": {"CIV": 2241, "GHA": 654, "WORLD": 5016},
    "2023/24": {"CIV": 1674, "GHA": 449, "WORLD": 4368},
}
# How the share is written in running text, on Home and Supply alike.
SHARE_TEXT: str = "more than half"

# Harvest of Côte d'Ivoire and Ghana together, 2023/24 against 2022/23.
HARVEST_DROP_CIV_GHA = Fact(
    value=-27.0, text="27\u00a0%", period="2023/24", source="icco_2025",
    where="Production of cocoa beans, Côte d'Ivoire and Ghana, 2022/23 vs. 2023/24")

# Port arrivals in Côte d'Ivoire at the end of the 2016/17 crop year.
CIV_ARRIVALS_2016_17 = Fact(
    value=2.015, text="2.015 million tonnes", period="2016/17", source="icco_2017",
    where="Cocoa market review September 2017, p. 1: cumulative port arrivals, up nearly 30 %")

# Fixed farmgate price of Côte d'Ivoire from 1 October 2024 (main crop 2024/25).
CIV_FARMGATE_2024_25 = Fact(
    value=1800.0, text="1,800 CFA francs per kg", period="2024/25 main crop",
    source="reuters_2024", where="Reuters wire of 30 Sep 2024, first paragraph")

# Lindt & Sprüngli, first half of 2026 (as on the Overview page).
LINDT_PRICE_H1_2026 = Fact(value=11.8, text="11.8\u00a0%", period="H1 2026",
                           source="lindt_2026", where="Half-year results 2026, pricing")
LINDT_VOLUME_H1_2026 = Fact(value=-7.5, text="7.5\u00a0%", period="H1 2026",
                            source="lindt_2026", where="Half-year results 2026, volume")

# Harvest calendar of Côte d'Ivoire (ICCO FAQ): main crop and mid-crop.
CIV_MAIN_CROP = Fact(value=0.0, text="Oct–Mar", period="every season", source="icco_faq",
                     where="FAQ: Do all cocoa producing countries share the same harvest season?")
CIV_MID_CROP = Fact(value=0.0, text="May–Aug", period="every season", source="icco_faq",
                    where="FAQ: harvest table, mid-crop Côte d'Ivoire")
# El Niño warning of Côte d'Ivoire's weather agency (Sodexam), November 2026.
ENSO_WARNING_2026_27 = Fact(value=-25.0, text="21 to 25\u00a0%", period="2026/27",
                            source="reuters_2026", where="Reuters, 11 Nov 2026, first paragraph")
