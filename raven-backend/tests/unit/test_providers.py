"""Unit tests for provider helper functions in raven.routers.generations.

The full provider entry points (oolama_generate_local, openrouter_generate,
oolama_generate_server) take FastAPI session dependencies and call into
handle_generation_result(); they are exercised by integration tests instead
of being unit-tested in isolation.

This file covers the pure / network-only helpers that those entry points
build on:
  - check_ollama_available(address, auth) - HTTP probe via requests
  - replace_dates(text) - pure regex
  - minify_json(json_string) - pure JSON round-trip
"""

from unittest.mock import MagicMock, patch

from requests.exceptions import ConnectionError as RequestsConnectionError

from raven_backend.routers.generations import (
    check_ollama_available,
    minify_json,
    replace_dates,
)

# ---------------------------------------------------------------------------
# replace_dates
# ---------------------------------------------------------------------------


def test_replace_dates_redacts_dd_mm_yyyy():
    assert replace_dates("Befund vom 17.04.2026") == "Befund vom [date]"


def test_replace_dates_handles_multiple_occurrences():
    assert replace_dates("01.01.2024 und 31.12.2025") == "[date] und [date]"


def test_replace_dates_leaves_other_strings_untouched():
    assert replace_dates("Patient ID 12345") == "Patient ID 12345"
    assert replace_dates("") == ""


def test_replace_dates_does_not_match_partial_dates():
    # Single-digit months / years should NOT be replaced
    assert replace_dates("1.4.2026") == "1.4.2026"


# ---------------------------------------------------------------------------
# minify_json
# ---------------------------------------------------------------------------


def test_minify_json_strips_whitespace():
    pretty = '{\n  "a": 1,\n  "b": [1, 2, 3]\n}'
    assert minify_json(pretty) == '{"a":1,"b":[1,2,3]}'


def test_minify_json_preserves_unicode():
    assert minify_json('{"name": "Müller"}') == '{"name":"M\\u00fcller"}'


# ---------------------------------------------------------------------------
# check_ollama_available
#
# The function uses `requests` (not httpx), so we patch requests.get directly
# rather than using respx.
# ---------------------------------------------------------------------------


@patch("raven_backend.routers.generations.requests.get")
def test_check_ollama_available_returns_true_on_200(mock_get):
    mock_get.return_value = MagicMock(status_code=200)
    assert check_ollama_available() is True
    mock_get.assert_called_once_with("http://localhost:11434/api/version", timeout=2, auth=None)


@patch("raven_backend.routers.generations.requests.get")
def test_check_ollama_available_returns_false_on_500(mock_get):
    mock_get.return_value = MagicMock(status_code=500)
    assert check_ollama_available() is False


@patch("raven_backend.routers.generations.requests.get")
def test_check_ollama_available_returns_false_on_connection_error(mock_get):
    mock_get.side_effect = RequestsConnectionError("refused")
    assert check_ollama_available() is False


@patch("raven_backend.routers.generations.requests.get")
def test_check_ollama_available_returns_false_on_unauthorized(mock_get):
    mock_get.return_value = MagicMock(status_code=401)
    assert check_ollama_available(address="http://racoon.example.com/api/version") is False
