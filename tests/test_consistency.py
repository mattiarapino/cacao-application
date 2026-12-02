"""Consistency checks across files (base plan 11.2): palette, sources, facts, navigation.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import ast
import re

from cocoa_risk import config, content, content_price, facts, references

PALETTE = {v.upper() for v in config.PALETTE.values()}
COMPARE = {c.upper() for c in config.COMPARE_COLORS}
HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def _code_files():
    """All Python files of the app code (cocoa_risk and views)."""
    for folder in ("cocoa_risk", "views"):
        yield from (config.BASE_DIR / folder).rglob("*.py")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_only_palette_colours_in_code_and_css():
    """Every hex colour is from the palette; the three Compare colours only in Compare files."""
    for path in [*_code_files(), config.CSS_FILE]:
        found = {h.upper() for h in HEX.findall(path.read_text(encoding="utf-8"))}
        allowed = PALETTE | (COMPARE if path.name in ("compare.py", "compare_logic.py", "config.py")
                             else set())
        assert found <= allowed, f"{path.name}: {found - allowed}"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_home_sources_appear_word_for_word_in_central_list():
    """Home sources appear word for word in central list."""
    fulls = {references.entry(r.key) for r in references.REFERENCES}
    for entry in content.SOURCES:
        assert entry in fulls, entry[:60]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_home_and_price_state_the_same_harvest_drop():
    """Home and price state the same harvest drop."""
    home = " ".join(f["text"] for f in content.PROBLEM_FACTS)
    assert f"fell by {facts.HARVEST_DROP_CIV_GHA.text}" in home
    assert facts.HARVEST_DROP_CIV_GHA.period in home
    price = " ".join(e["text"] for e in content_price.FIXED_EVENTS)
    assert facts.HARVEST_DROP_CIV_GHA.text in price
    lindt = " ".join(f["text"] for f in content.PROBLEM_FACTS)
    assert facts.LINDT_PRICE_H1_2026.text in lindt and facts.LINDT_VOLUME_H1_2026.text in lindt


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_fixed_events_have_known_sources_and_valid_dates():
    """Fixed events have known sources and valid dates."""
    for event in content_price.FIXED_EVENTS:
        assert event["source"] in references.BY_KEY
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", event["date"])


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_navigation_files_exist_with_docstring():
    """Navigation files exist with docstring."""
    for item in config.NAV_ITEMS:
        path = config.BASE_DIR / item["file"]
        assert path.exists(), item["file"]
        assert ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))), item["file"]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_navigation_follows_base_plan_order():
    """Navigation follows base plan order."""
    order = ["Home", "Price", "Supply & climate", "Compare", "Risk forecast", "Procurement", "Data"]
    titles = [item["title"] for item in config.NAV_ITEMS]
    assert titles == [t for t in order if t in titles]


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_new_modules_have_docstrings():
    """New modules have docstrings."""
    for name in ("ui", "charts", "state", "formatting", "references", "facts", "price_logic",
                 "content_price", "procurement_logic", "content_procurement"):
        path = config.BASE_DIR / "cocoa_risk" / f"{name}.py"
        assert ast.get_docstring(ast.parse(path.read_text(encoding="utf-8"))), name


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_supply_uses_the_same_share_and_drop_as_home():
    """Supply uses the same share and drop as home."""
    from cocoa_risk import content_supply, supply_logic
    home = " ".join(v for v in vars(content).values() if isinstance(v, str))
    home += " ".join(f["text"] for f in content.PROBLEM_FACTS)
    assert facts.SHARE_TEXT in home
    assert facts.SHARE_TEXT in content_supply.GEO_TEXT and "2022/23" in content_supply.GEO_TEXT
    assert facts.HARVEST_DROP_CIV_GHA.text in home
    assert f"{abs(supply_logic.harvest_change()):.0f}\u00a0%" == facts.HARVEST_DROP_CIV_GHA.text
    assert 50 <= supply_logic.share("2022/23")["both"] < 60  # "more than half" (57.7 %)
    assert facts.ENSO_WARNING_2026_27.text in content_supply.ENSO_TEXT


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_procurement_uses_the_quick_picks_and_default_of_home():
    """Procurement uses the quick picks and default of home."""
    from cocoa_risk import content_procurement
    assert content_procurement.QTY_PICKS == content.QUANTITY_PICKS
    assert content_procurement.QTY_DEFAULT == content.QUANTITY_DEFAULT
    assert content_procurement.QTY_MAX == content.QUANTITY_MAX
