"""Shared test setup: make the project importable and give each test its own empty database.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import sys
from pathlib import Path

import pytest

# Make the project folder importable, so a plain `pytest` finds the cocoa_risk package.
# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cocoa_risk import config, db  # noqa: E402


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the app to a fresh database file in a temporary folder and create the tables.

    The real data/cocoa.db is never touched by tests.
    """
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    return tmp_path / "test.db"


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
@pytest.fixture(autouse=True)
def fresh_cache():
    """Each test starts with an empty Streamlit cache, so no result leaks between test databases."""
    import streamlit as st

    st.cache_data.clear()
    yield
    st.cache_data.clear()
