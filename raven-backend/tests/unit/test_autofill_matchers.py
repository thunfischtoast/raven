"""Unit tests for backend.routers.ratings._find_best_match.

Uses SimpleNamespace stand-ins for RatingItem because the function only
reads .rating_id, .value, .accepted, .correct_answer, .correct_source -
no ORM machinery is exercised.
"""

from types import SimpleNamespace

from raven_backend.routers.ratings import _find_best_match


def _make_item(
    rating_id,
    value,
    accepted=True,
    correct_answer=None,
    correct_source=None,
):
    return SimpleNamespace(
        rating_id=rating_id,
        value=value,
        accepted=accepted,
        correct_answer=correct_answer,
        correct_source=correct_source,
    )


def test_value_match_with_no_current_source():
    """Accepted item with matching value and no current source should match."""
    existing_items = {(1, "diagnosis"): _make_item(1, "pneumonia", accepted=True)}
    rating_to_response = {1: {"diagnosis__source": "Patient has pneumonia."}}

    match, match_type = _find_best_match(
        "diagnosis", "pneumonia", None, existing_items, rating_to_response
    )
    assert match is not None
    assert match_type == "value_match"
    assert match.value == "pneumonia"


def test_value_match_with_matching_normalized_source():
    """Accepted item with matching value and source (after period normalization) should match."""
    existing_items = {(1, "diagnosis"): _make_item(1, "pneumonia", accepted=True)}
    rating_to_response = {1: {"diagnosis__source": "Patient has pneumonia"}}  # no period

    match, match_type = _find_best_match(
        "diagnosis", "pneumonia", "Patient has pneumonia.", existing_items, rating_to_response
    )
    assert match is not None
    assert match_type == "value_match"
    assert match.value == "pneumonia"


def test_value_mismatch_sources_yields_no_value_match():
    """Accepted item with matching value but mismatched source should not value_match."""
    existing_items = {(1, "diagnosis"): _make_item(1, "pneumonia", accepted=True)}
    rating_to_response = {1: {"diagnosis__source": "Patient has pneumonia."}}

    match, match_type = _find_best_match(
        "diagnosis", "pneumonia", "Wholly different source", existing_items, rating_to_response
    )
    # Sources don't match, so no value_match. May return None or a copy_from_source if conditions apply.
    if match is not None:
        assert match_type != "value_match"


def test_correct_answer_match_for_unaccepted_item():
    """Unaccepted item with correct_answer matching current value should correct_answer_match."""
    existing_items = {
        (2, "diagnosis"): _make_item(2, "bronchitis", accepted=False, correct_answer="pneumonia"),
    }
    rating_to_response = {2: {"diagnosis__source": None}}

    match, match_type = _find_best_match(
        "diagnosis", "pneumonia", None, existing_items, rating_to_response
    )
    assert match is not None
    assert match_type == "correct_answer_match"
    assert match.correct_answer == "pneumonia"


def test_no_match_returns_none_tuple():
    """No matching scenarios should return (None, None)."""
    existing_items = {(3, "diagnosis"): _make_item(3, "something-else", accepted=True)}
    rating_to_response = {3: {}}

    match, match_type = _find_best_match(
        "diagnosis", "pneumonia", None, existing_items, rating_to_response
    )
    assert match is None
    assert match_type is None


def test_empty_existing_items_returns_none_tuple():
    """Empty existing_items dict should return (None, None)."""
    match, match_type = _find_best_match("diagnosis", "pneumonia", None, {}, {})
    assert match is None
    assert match_type is None
