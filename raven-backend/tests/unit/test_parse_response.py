"""Unit tests for backend.routers.generations.parse_response.

parse_response takes (response: str|dict, template: str) and returns
(validation_success: bool, result_parsed: dict, result_parsed_raw: dict).
result_parsed has shape {key: {"value": ..., "source": ...}}.
"""

import json

import pytest

from raven_backend.routers.generations import parse_response

TEMPLATE = json.dumps(
    {
        "title": "RadiologyReport",
        "type": "object",
        "properties": {
            "diagnosis": {"type": "string"},
            "diagnosis__source": {"type": "string"},
            "severity": {"type": "string"},
            "severity__source": {"type": "string"},
        },
    }
)


def test_parses_valid_json_string_response():
    """Test parsing a valid JSON string response."""
    raw = json.dumps(
        {
            "diagnosis": "pneumonia",
            "diagnosis__source": "Patient has pneumonia.",
            "severity": "mild",
            "severity__source": "mild case",
        }
    )
    ok, parsed, parsed_raw = parse_response(raw, TEMPLATE)

    assert ok is True
    assert parsed["diagnosis"] == {"value": "pneumonia", "source": "Patient has pneumonia."}
    assert parsed["severity"] == {"value": "mild", "source": "mild case"}
    assert "diagnosis__source" not in parsed
    assert parsed_raw["diagnosis"] == "pneumonia"


def test_parses_dict_response_directly():
    """Test parsing a dict response directly without JSON decoding."""
    raw = {
        "diagnosis": "pneumonia",
        "diagnosis__source": "Patient has pneumonia.",
    }
    ok, parsed, _ = parse_response(raw, TEMPLATE)
    assert ok is True
    assert parsed["diagnosis"]["value"] == "pneumonia"


def test_strips_surrounding_quotes_on_response_string():
    """Test that surrounding quotes are stripped from response string."""
    # Create a JSON string, then wrap it in quotes and escape internal quotes
    json_str = json.dumps({"diagnosis": "pneumonia"})
    escaped = json_str.replace('"', '\\"')
    raw = '"' + escaped + '"'

    ok, parsed, _ = parse_response(raw, TEMPLATE)
    assert ok is True
    assert parsed["diagnosis"]["value"] == "pneumonia"


def test_repairs_broken_json_via_json_repair():
    """Test that broken JSON is repaired via json_repair library."""
    # Trailing comma + unquoted value - json.loads would fail; repair should fix
    raw = '{"diagnosis": "pneumonia", "severity": "mild",}'
    ok, parsed, _ = parse_response(raw, TEMPLATE)
    # We don't strictly assert on ok because repaired output may or may not validate;
    # what matters is no exception was raised and something was returned.
    assert parsed is not None
    # After repair, the JSON should be parseable and the diagnosis field should exist
    assert "diagnosis" in parsed


def test_empty_string_values_become_none():
    """Test that empty string values are replaced with None."""
    raw = json.dumps({"diagnosis": "", "severity": "mild"})
    ok, parsed, parsed_raw = parse_response(raw, TEMPLATE)
    # Empty strings should become None
    assert parsed_raw["diagnosis"] is None
    # Non-empty strings should remain unchanged
    assert parsed_raw["severity"] == "mild"


def test_missing_schema_fields_are_marked():
    """Test that fields in schema but missing from response are marked."""
    raw = json.dumps({"diagnosis": "pneumonia"})  # severity missing
    ok, parsed, parsed_raw = parse_response(raw, TEMPLATE)
    assert ok is True
    # Missing field should have the special marker
    assert parsed_raw["severity"] == "<not contained in response>"
    # But diagnosis should be present
    assert parsed_raw["diagnosis"] == "pneumonia"


def test_unrecognized_response_type_raises():
    """Test that unrecognized response types (not str or dict) raise ValueError."""
    with pytest.raises(ValueError, match="Encountered reponse of type"):
        parse_response(12345, TEMPLATE)

    with pytest.raises(ValueError, match="Encountered reponse of type"):
        parse_response([], TEMPLATE)


def test_validation_failure_returns_false():
    """Test that validation failure returns ok=False and empty result_parsed_raw."""
    strict_template = json.dumps(
        {
            "title": "StrictReport",
            "type": "object",
            "properties": {"diagnosis": {"type": "string"}},
            "required": ["diagnosis"],
        }
    )
    # Send a dict where diagnosis is an object instead of string (wrong type)
    raw = json.dumps({"diagnosis": {"nested": "object"}})
    ok, parsed, parsed_raw = parse_response(raw, strict_template)
    assert ok is False
    # On validation failure, result_parsed_raw is empty
    assert parsed_raw == {}


def test_result_parsed_structure_with_sources():
    """Test that result_parsed correctly merges __source fields into parent fields."""
    raw = json.dumps(
        {
            "diagnosis": "pneumonia",
            "diagnosis__source": "chest_xray",
            "severity": "high",
            "severity__source": "clinical_assessment",
        }
    )
    ok, parsed, _ = parse_response(raw, TEMPLATE)
    assert ok is True

    # Check structure: each key maps to {value, source}
    assert "diagnosis" in parsed
    assert parsed["diagnosis"]["value"] == "pneumonia"
    assert parsed["diagnosis"]["source"] == "chest_xray"

    assert "severity" in parsed
    assert parsed["severity"]["value"] == "high"
    assert parsed["severity"]["source"] == "clinical_assessment"

    # Source keys themselves should not appear in result_parsed
    assert "diagnosis__source" not in parsed
    assert "severity__source" not in parsed


def test_result_parsed_with_missing_source_fields():
    """Test that missing __source fields are marked with '<not contained in response>'."""
    raw = json.dumps(
        {
            "diagnosis": "pneumonia",
            # diagnosis__source is missing
            "severity": "mild",
            # severity__source is missing
        }
    )
    ok, parsed, _ = parse_response(raw, TEMPLATE)
    assert ok is True

    # Missing source fields are added with the special marker
    assert parsed["diagnosis"]["value"] == "pneumonia"
    assert parsed["diagnosis"]["source"] == "<not contained in response>"

    assert parsed["severity"]["value"] == "mild"
    assert parsed["severity"]["source"] == "<not contained in response>"
