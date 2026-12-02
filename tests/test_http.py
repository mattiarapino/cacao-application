"""Tests for the shared download helper (cocoa_risk/sources/http.py). Run without internet.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
import pytest
import requests

from cocoa_risk.sources import http


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
class FakeResponse:
    """Minimal HTTP response with a status code."""
    def __init__(self, status):
        """Store the status code."""
        self.status_code = status

    def raise_for_status(self):
        """Raise like requests does for codes of 400 and above."""
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def run_with(monkeypatch, answers):
    """Let requests.get return the given answers in order; count calls; skip real waiting."""
    calls = []

    def fake_get(url, params=None, timeout=None):
        """Return the next prepared answer or raise the prepared error."""
        calls.append(url)
        answer = answers[len(calls) - 1]
        if isinstance(answer, Exception):
            raise answer
        return FakeResponse(answer)

    monkeypatch.setattr(http.requests, "get", fake_get)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    return calls


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_waits_and_retries_after_rate_limit(monkeypatch):
    """Waits and retries after rate limit."""
    calls = run_with(monkeypatch, [429, 429, 200])
    assert http.get("https://example.org").status_code == 200
    assert len(calls) == 3


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_gives_up_after_too_many_rate_limits(monkeypatch):
    """Gives up after too many rate limits."""
    run_with(monkeypatch, [429, 429, 429, 429])
    with pytest.raises(requests.HTTPError):
        http.get("https://example.org")


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_retries_once_after_connection_error(monkeypatch):
    """Retries once after connection error."""
    calls = run_with(monkeypatch, [requests.ConnectionError(), 200])
    assert http.get("https://example.org").status_code == 200
    assert len(calls) == 2


# GenAI: generated (Claude) from team acceptance criteria; run and checked by the team
def test_offline_raises_connection_error(monkeypatch):
    """Offline raises connection error."""
    run_with(monkeypatch, [requests.ConnectionError(), requests.ConnectionError()])
    with pytest.raises(requests.ConnectionError):
        http.get("https://example.org")
