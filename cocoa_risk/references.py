"""Central list of all sources of the app in APA 7 style (base plan 10.2, R1-S3).

Pages cite a source in short form, e.g. "Yahoo Finance (2026)", through
short(key); the full list is shown on the Data page. The Overview page keeps its
own list in content.SOURCES; a test checks that every entry there appears here
word for word.

"{retrieved}" is replaced with the date of the last successful data update.
Italics are written with *...* (Markdown).

APA 7 letters (2026a, 2026b) for several data sets of the same author and year
(decision E3) are added in the final pass, together with the short citations on
the Overview page, so both stay identical.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

from dataclasses import dataclass


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_consistency.py
@dataclass(frozen=True)
class Reference:
    """One source.

    Attributes:
        key: Short unique name used in the code, e.g. "yahoo_ccf".
        author: Author as written in a short citation, e.g. "Yahoo Finance".
        year: Year as written in a short citation, e.g. "2026".
        full: Full APA 7 entry, with the year as plain "(2026)"; the letter for several
            works of one author in one year (2026a, 2026b) is added by entry().
        kind: "data" (data set), "text" (report or study) or "soft" (software and AI),
            for the filter on the Data page.
    """

    key: str
    author: str
    year: str
    full: str
    kind: str = "data"


# Alphabetical by the full entry, as in an APA 7 reference list; works of the same
# author by year, with "n.d." first (APA 7).
# GenAI: generated (Claude) from team spec; team-reviewed; checked in test_foundation.py + test_consistency.py
REFERENCES: tuple[Reference, ...] = (
    Reference(
        "claude", "Anthropic", "2026",
        "Anthropic. (2026). *Claude* [Large language model]. https://claude.ai", "soft"),
    Reference(
        "yfinance", "Aroussi", "2026",
        "Aroussi, R. (2026). *yfinance* (Version 1.8.0) [Computer software]. "
        "https://github.com/ranaroussi/yfinance", "soft"),
    Reference(
        "fred_dexszus", "Board of Governors of the Federal Reserve System", "2026",
        "Board of Governors of the Federal Reserve System. (2026). *Swiss francs to U.S. dollar "
        "spot exchange rate (DEXSZUS)* [Data set]. FRED, Federal Reserve Bank of St. Louis. "
        "Retrieved {retrieved}, from https://fred.stlouisfed.org/series/DEXSZUS"),
    Reference(
        "fred_dexuseu", "Board of Governors of the Federal Reserve System", "2026",
        "Board of Governors of the Federal Reserve System. (2026). *U.S. dollars to euro spot "
        "exchange rate (DEXUSEU)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from https://fred.stlouisfed.org/series/DEXUSEU"),
    Reference(
        "fred_dexusuk", "Board of Governors of the Federal Reserve System", "2026",
        "Board of Governors of the Federal Reserve System. (2026). *U.S. dollars to U.K. pound "
        "sterling spot exchange rate (DEXUSUK)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from https://fred.stlouisfed.org/series/DEXUSUK"),
    Reference(
        "breiman_2001", "Breiman", "2001",
        "Breiman, L. (2001). Random forests. *Machine Learning, 45*(1), 5–32. "
        "https://doi.org/10.1023/A:1010933404324", "text"),
    Reference(
        "cftc_cot", "Commodity Futures Trading Commission", "2026",
        "Commodity Futures Trading Commission. (2026). *Commitments of Traders: Legacy futures "
        "only, cocoa (ICE Futures U.S.)* [Data set]. Retrieved {retrieved}, from "
        "https://publicreporting.cftc.gov/resource/6dca-aqww"),
    Reference(
        "nyfed_gscpi", "Federal Reserve Bank of New York", "2026",
        "Federal Reserve Bank of New York. (2026). *Global Supply Chain Pressure Index (GSCPI)* "
        "[Data set]. Retrieved {retrieved}, from https://www.newyorkfed.org/research/policy/gscpi"),
    Reference(
        "era5", "Hersbach et al.", "2020",
        "Hersbach, H., Bell, B., Berrisford, P., et al. (2020). The ERA5 global reanalysis. "
        "*Quarterly Journal of the Royal Meteorological Society, 146*(730), 1999–2049. "
        "https://doi.org/10.1002/qj.3803", "text"),
    Reference(
        "icco_faq", "International Cocoa Organization", "n.d.",
        "International Cocoa Organization. (n.d.). *FAQ*. Retrieved November 26, 2026, from "
        "https://www.icco.org/faq/", "text"),
    Reference(
        "icco_2017", "International Cocoa Organization", "2017",
        "International Cocoa Organization. (2017). *Cocoa market review: September 2017* "
        "[Report]. https://www.icco.org/wp-content/uploads/2019/07/"
        "ICCO-Monthly-Cocoa-Market-Review-September-2017.pdf", "text"),
    Reference(
        "icco_2025", "International Cocoa Organization", "2025",
        "International Cocoa Organization. (2025, May 30). *Production of cocoa beans* "
        "(Quarterly Bulletin of Cocoa Statistics, Vol. 51, No. 2) [Data set]. "
        "https://www.icco.org/production_qbcs-li-no-2", "text"),
    Reference(
        "imf_cocoa", "International Monetary Fund", "2026",
        "International Monetary Fund. (2026). *Global price of cocoa (PCOCOUSDM)* [Data set]. "
        "FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from "
        "https://fred.stlouisfed.org/series/PCOCOUSDM"),
    Reference(
        "imf_coffee", "International Monetary Fund", "2026",
        "International Monetary Fund. (2026). *Global price of coffee, other mild Arabica "
        "(PCOFFOTMUSDM)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from https://fred.stlouisfed.org/series/PCOFFOTMUSDM"),
    Reference(
        "imf_palm_oil", "International Monetary Fund", "2026",
        "International Monetary Fund. (2026). *Global price of palm oil (PPOILUSDM)* [Data set]. "
        "FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from https://fred.stlouisfed.org/series/PPOILUSDM"),
    Reference(
        "imf_sugar", "International Monetary Fund", "2026",
        "International Monetary Fund. (2026). *Global price of sugar, No. 11, world "
        "(PSUGAISAUSDM)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from https://fred.stlouisfed.org/series/PSUGAISAUSDM"),
    Reference(
        "lindt_2026", "Lindt & Sprüngli", "2026",
        "Lindt & Sprüngli. (2026, July 21). *Half-year results 2026* [Press release]. "
        "https://www.lindt-spruengli.com/media/l5nhjcnj/media-release-half-year-results-2026.pdf", "text"),
    Reference(
        "natural_earth", "Natural Earth", "n.d.",
        "Natural Earth. (n.d.). *Admin 0 – Countries, 1:110m* [Data set]. "
        "https://www.naturalearthdata.com/"),
    Reference(
        "noaa_roni", "NOAA Climate Prediction Center", "2026",
        "NOAA Climate Prediction Center. (2026). *Relative Oceanic Niño Index (RONI)* [Data set]. "
        "Retrieved {retrieved}, from https://www.cpc.ncep.noaa.gov/data/indices/RONI.ascii.txt"),
    Reference(
        "pedregosa_2011", "Pedregosa et al.", "2011",
        "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, "
        "M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., "
        "Brucher, M., Perrot, M., & Duchesnay, É. (2011). Scikit-learn: Machine learning in Python. "
        "*Journal of Machine Learning Research, 12*, 2825–2830. "
        "https://jmlr.org/papers/v12/pedregosa11a.html", "soft"),
    Reference(
        "reuters_2024", "Reuters", "2024",
        "Reuters. (2024, September 30). *Ivory Coast raises cocoa farmgate price by 20% for "
        "2024/25 main crop*. CNBC Africa. https://cnbcafrica.com/wire/650835", "text"),
    Reference(
        "reuters_2026", "Reuters", "2026",
        "Reuters. (2026, November 11). *Ivory Coast cocoa production could fall 25% from El Nino: "
        "weather agency*. Business Day. https://www.businessday.co.za/world/africa/"
        "2026-11-11-ivory-coast-cocoa-production-could-fall-25-from-el-nino-weather-agency/", "text"),
    Reference(
        "streamlit", "Streamlit", "2026",
        "Streamlit. (2026). *Streamlit* (Version 1.67.0) [Computer software]. "
        "https://streamlit.io", "soft"),
    Reference(
        "eia_brent", "U.S. Energy Information Administration", "2026",
        "U.S. Energy Information Administration. (2026). *Crude oil prices: Brent – Europe "
        "(DCOILBRENTEU)* [Data set]. FRED, Federal Reserve Bank of St. Louis. Retrieved {retrieved}, from https://fred.stlouisfed.org/series/DCOILBRENTEU"),
    Reference(
        "yahoo_barn", "Yahoo Finance", "2026",
        "Yahoo Finance. (2026). *Barry Callebaut AG (BARN.SW)* [Data set]. Retrieved {retrieved}, "
        "from https://finance.yahoo.com/quote/BARN.SW/"),
    Reference(
        "yahoo_lisn", "Yahoo Finance", "2026",
        "Yahoo Finance. (2026). *Chocoladefabriken Lindt & Sprüngli AG (LISN.SW)* [Data set]. "
        "Retrieved {retrieved}, from https://finance.yahoo.com/quote/LISN.SW/"),
    Reference(
        "yahoo_ccf", "Yahoo Finance", "2026",
        "Yahoo Finance. (2026). *Cocoa futures (CC=F)* [Data set]. Retrieved {retrieved}, from "
        "https://finance.yahoo.com/quote/CC=F/"),
    Reference(
        "open_meteo", "Zippenfenig", "2023",
        "Zippenfenig, P. (2023). *Open-Meteo.com weather API* [Computer software]. Zenodo. "
        "https://doi.org/10.5281/zenodo.7970649"),
)

BY_KEY: dict[str, Reference] = {r.key: r for r in REFERENCES}


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_consistency.py
def _year_labels() -> dict[str, str]:
    """APA 7: several works of one author in one year get a, b, c in list order
    (alphabetical by title), e.g. Yahoo Finance 2026a, 2026b, 2026c."""
    # Group references by author and year.
    groups: dict[tuple[str, str], list[str]] = {}
    for r in REFERENCES:
        groups.setdefault((r.author, r.year), []).append(r.key)
    labels = {}
    # Same author and year: add a, b, c ... (APA 7), otherwise only the year.
    for (_, year), keys in groups.items():
        for i, k in enumerate(keys):
            sep = "-" if year == "n.d." else ""
            labels[k] = f"{year}{sep}{'abcdefgh'[i]}" if len(keys) > 1 else year
    return labels


YEAR_LABEL: dict[str, str] = _year_labels()


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_consistency.py
def entry(key: str) -> str:
    """Full APA 7 entry with the year letter, still with "{retrieved}" to fill in."""
    ref = BY_KEY[key]
    label = YEAR_LABEL[key]
    if label == ref.year:
        return ref.full
    return ref.full.replace(f"({ref.year}", f"({label}", 1)


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_consistency.py
def short(key: str) -> str:
    """Short citation in running text: "yahoo_ccf" -> "Yahoo Finance (2026c)"."""
    return f"{BY_KEY[key].author} ({YEAR_LABEL[key]})"


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_app.py + test_consistency.py
def parenthetical(key: str) -> str:
    """Short citation in brackets: "icco_2025" -> "International Cocoa Organization, 2025"."""
    return f"{BY_KEY[key].author}, {YEAR_LABEL[key]}"
