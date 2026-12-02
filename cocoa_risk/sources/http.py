"""Shared download helper for all loaders: timeout, retries, clear errors.

Written with the help of Claude (Anthropic), see docs/ai_log.md.
"""
from __future__ import annotations

import time

import requests

from cocoa_risk import config

# Open-Meteo allows a limited number of requests per minute and answers 429 above
# it ("try again in one minute"). Seen during the first full load (step 4).
RATE_LIMIT_WAIT_SECONDS = 61


# GenAI: generated (Claude) from team spec; team-reviewed; tested in test_http.py
def get(url: str, params: dict | None = None, retries: int = 1,
        rate_limit_retries: int = 3) -> requests.Response:
    """Download a URL and return the response, or raise an error.

    No custom User-Agent is sent on purpose: FRED stalls requests with an unknown
    User-Agent (found in the smoke test, step 0) but answers the requests default.

    Args:
        url: Address of the API.
        params: Query parameters, added to the URL by requests (safely encoded).
        retries: How many times a failed connection or timeout is tried again.
        rate_limit_retries: How many times to wait a minute and try again after
            HTTP 429 "Too Many Requests".

    Returns:
        The response with a status code below 400.

    Raises:
        requests.ConnectionError: No internet or the host is unreachable (shown as "offline").
        requests.Timeout: The API did not answer in time.
        requests.HTTPError: The API answered with an error code (4xx/5xx).
    """
    # Count network failures and "too many requests" answers separately.
    failed, limited = 0, 0
    while True:
        try:
            response = requests.get(url, params=params, timeout=config.HTTP_TIMEOUT)
        except (requests.ConnectionError, requests.Timeout):
            if failed >= retries:
                raise
            failed += 1
            time.sleep(2)  # short pause before the next try
            continue
        # HTTP 429: the API wants a pause, then the same request again.
        if response.status_code == 429 and limited < rate_limit_retries:
            limited += 1
            time.sleep(RATE_LIMIT_WAIT_SECONDS)  # the API asks to wait one minute
            continue
        # Any other HTTP error is raised to the caller.
        response.raise_for_status()
        return response
