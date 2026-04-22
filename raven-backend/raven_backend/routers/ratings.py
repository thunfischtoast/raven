import json
from datetime import datetime

from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from sqlmodel import select

from raven_backend.database import (
    SessionDep,
    create_rating,
    create_rating_item,
    delete_rating,
    get_correct_answers_for_key,
    get_rating,
    get_rating_item,
    get_rating_items,
    get_ratings_for_generation,
)
from raven_backend.models import (
    CorrectAnswersResponse,
    Generation,
    Rating,
    RatingItem,
    RatingItemCreate,
    RatingsResponse,
    RatingWithItemCount,
    Template,
)
from raven_backend.routers.generations import get_generation
from raven_backend.utils.logging_config import setup_logger

# loading variables from .env file
load_dotenv()

router = APIRouter(prefix="/ratings", tags=["Ratings"])
logger = setup_logger(__name__)


@router.post("/{generation_id}", response_model=Rating)
def create_new_rating(generation_id: int, session: SessionDep) -> Rating:
    """Create a new rating for a generation"""
    try:
        rating = create_rating(generation_id=generation_id, session=session)
        return rating
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating rating: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.delete("/{rating_id}")
def delete_rating_by_id(rating_id: int, session: SessionDep) -> dict:
    """Delete a rating by ID"""
    try:
        return delete_rating(rating_id, session)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Rating not found")


@router.get("/generations/{generation_id}/ratings", response_model=RatingsResponse)
def get_ratings_by_generation(generation_id: int, session: SessionDep) -> RatingsResponse:
    """Get all ratings for a specific generation with their item counts"""
    try:
        ratings = get_ratings_for_generation(generation_id=generation_id, session=session)

        # Get item counts and check completeness for each rating
        ratings_with_counts = []
        for rating in ratings:
            rating_with_item_count = get_rating_with_item_count(rating.id, session=session)

            ratings_with_counts.append(rating_with_item_count)

        return RatingsResponse(ratings=ratings_with_counts)
    except FileExistsError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving ratings: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


def get_rating_with_item_count(rating_id: int, session: SessionDep) -> RatingWithItemCount:
    rating = get_rating(rating_id=rating_id, session=session)

    # Get the generation to access its template
    generation = session.get(Generation, rating.generation_id)
    if not generation:
        logger.error(f"Could not find generation {rating.generation_id}")
        return rating

    if generation.template_id:
        # Get the template to count required fields
        template = session.get(Template, generation.template_id)
    else:
        template = Template(name="temp", schema_model_json=json.loads(generation.template))
    if not template:
        logger.error(f"Could not find Template {generation.template_id}")
        return rating

    # Count required fields in template (excluding __source fields)
    template_properties = template.schema_model_json.get("properties", {})
    required_fields = len(
        [key for key in template_properties.keys() if not key.endswith("__source")]
    )

    # Get current item count
    item_count = len(get_rating_items(rating.id, session))

    return RatingWithItemCount(
        id=rating.id,
        generation_id=rating.generation_id,
        created_at=rating.created_at,
        item_count=item_count,
        complete=(item_count == required_fields),
    )


@router.get("/{rating_id}", response_model=RatingWithItemCount)
def get_rating_by_id(rating_id: int, session: SessionDep) -> RatingWithItemCount:
    """Get a rating by its ID"""
    try:
        return get_rating_with_item_count(rating_id=rating_id, session=session)

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving rating: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/{rating_id}/items", response_model=RatingItem)
async def create_rating_item_for_rating(
    rating_id: int, rating_item: RatingItemCreate, session: SessionDep
) -> RatingItem:
    """Create a new rating item for a rating"""
    try:
        item = create_rating_item(
            rating_id=rating_id,
            key=rating_item.key,
            value=rating_item.value,
            user=rating_item.user,
            accepted=rating_item.accepted,
            deny_reason=rating_item.deny_reason,
            comments=rating_item.comments,
            correct_answer=rating_item.correct_answer,
            created_from=rating_item.created_from,
            has_source=rating_item.has_source,
            correct_source=rating_item.correct_source,
            source=rating_item.source,
            session=session,
        )
        return item
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating rating item: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{rating_id}/items/{key}", response_model=RatingItem)
def get_rating_item_by_key(rating_id: int, key: str, session: SessionDep) -> RatingItem:
    """Get a specific rating item by its rating ID and key"""
    try:
        item = get_rating_item(rating_id=rating_id, key=key, session=session)
        return item
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving rating item: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/{rating_id}/items", response_model=list[RatingItem])
def get_rating_items_by_rating_id(rating_id: int, session: SessionDep) -> list[RatingItem]:
    """Get all rating items for a specific rating"""
    try:
        items = get_rating_items(rating_id=rating_id, session=session)
        return items
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error retrieving rating items: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


def rreplace(string: str, find: str, replace: str, n_occurences: int) -> str:
    """
    Given a `string`, `find` and `replace` the first `n_occurences`
    found from the right of the string.
    """
    temp = string.rsplit(find, n_occurences)
    return replace.join(temp)


def _get_missing_keys_for_rating(
    rating_id: int, session: SessionDep
) -> tuple[set[str], Generation, Template]:
    """
    Get the missing rating item keys for a given rating.

    Returns:
        tuple: (missing_keys, generation, template)

    Raises:
        ValueError: If rating, generation, or template not found or invalid
    """
    rating = get_rating(rating_id=rating_id, session=session)

    generation = session.get(Generation, rating.generation_id)
    if not generation or not generation.report_id or not generation.template_id:
        raise ValueError("Rating's generation must have both report_id and template_id")

    template = session.get(Template, generation.template_id)
    if not template:
        raise ValueError(f"Template {generation.template_id} not found")

    # Get template properties excluding __source fields
    template_properties = template.schema_model_json.get("properties", {})
    required_keys = set(key for key in template_properties.keys() if not key.endswith("__source"))

    # Get existing rating items for this rating
    existing_items = get_rating_items(rating.id, session)
    existing_keys = {item.key for item in existing_items}

    # Find missing keys
    missing_keys = required_keys - existing_keys

    return missing_keys, generation, template


def _get_other_rating_responses(generation: Generation, session: SessionDep) -> dict[int, dict]:
    """
    Get responses from other ratings for the same report.

    Args:
        generation: The current generation
        session: Database session

    Returns:
        dict: Mapping of rating_id to generation response
    """
    # Find other ratings for the same report
    other_generations_stmt = select(Generation).where(
        Generation.report_id == generation.report_id, Generation.id != generation.id
    )
    other_generations = session.exec(other_generations_stmt).all()

    if not other_generations:
        return {}

    # Get all ratings for these other generations
    other_rating_ids = []
    for other_gen in other_generations:
        other_ratings = get_ratings_for_generation(other_gen.id, session)
        other_rating_ids.extend([r.id for r in other_ratings])

    if not other_rating_ids:
        return {}

    # Pre-fetch all other ratings and their generation responses
    other_ratings_stmt = select(Rating).where(Rating.id.in_(other_rating_ids))
    other_ratings = session.exec(other_ratings_stmt).all()

    # Create a mapping of rating_id to generation response
    rating_to_response = {}
    for rating in other_ratings:
        existing_generation = session.get(Generation, rating.generation_id)
        if existing_generation:
            existing_response = get_generation(
                existing_generation.id, session=session, return_copy=True
            ).result_parsed_raw
            rating_to_response[rating.id] = existing_response

    return rating_to_response


def _find_matching_rating_items(
    missing_key: str, other_rating_ids: list[int], session: SessionDep
) -> dict[tuple, RatingItem]:
    """
    Find matching rating items for a specific key from other ratings.

    Args:
        missing_key: The key to find matches for
        other_rating_ids: List of rating IDs to search in
        session: Database session

    Returns:
        dict: Mapping of (rating_id, key) to latest RatingItem
    """
    matching_items_stmt = (
        select(RatingItem)
        .where(
            RatingItem.rating_id.in_(other_rating_ids),
            RatingItem.key == missing_key,
        )
        .order_by(RatingItem.created_at.desc())
    )

    matching_items = session.exec(matching_items_stmt).all()

    # Get only the latest revision for each rating_id/key combination
    latest_items = {}
    for item in matching_items:
        key_combo = (item.rating_id, item.key)
        if key_combo not in latest_items or item.revision > latest_items[key_combo].revision:
            latest_items[key_combo] = item

    return latest_items


def _find_best_match(
    missing_key: str,
    current_value: any,
    current_source_value: any,
    existing_items: dict[tuple, RatingItem],
    rating_to_response: dict[int, dict],
) -> tuple[RatingItem, str] | tuple[None, None]:
    """
    Find the best matching rating item using three matching scenarios.

    Args:
        missing_key: The key being matched
        current_value: Current generation's value for this key
        current_source_value: Current generation's source value for this key
        existing_items: Latest rating items from existing ratings
        rating_to_response: Mapping of rating_id to generation response

    Returns:
        tuple: (existing_item, match_type) or (None, None) if no match found

    Match types:
        - "value_match": Key and value match, with source consideration
        - "correct_answer_match": Current value matches existing item's correct_answer
        - "copy_from_source": Current value and source are None/empty
    """
    best_match = None
    match_type = None
    current_source_key = f"{missing_key}__source"

    for existing_item in existing_items.values():
        # Get the source value from the pre-fetched existing generation's response
        existing_generation_response = rating_to_response.get(existing_item.rating_id)
        existing_source_value = (
            existing_generation_response.get(current_source_key)
            if existing_generation_response
            else None
        )

        if existing_item.accepted:
            # For accepted items, use original logic
            # Scenario A: key and value match, with source consideration
            if existing_item.value == current_value:
                if current_source_value is None:
                    # No source in current generation, accept the match
                    best_match = existing_item
                    match_type = "value_match"
                    break  # Exact match takes priority
                elif existing_source_value is not None and rreplace(
                    existing_source_value.strip(), ".", "", 1
                ) == rreplace(current_source_value.strip(), ".", "", 1):
                    # Both value and source match
                    best_match = existing_item
                    match_type = "value_match"
                    break  # Exact match takes priority
        else:
            # For unaccepted items, compare current value with correct_answer and current source with correct_source
            if existing_item.correct_answer == current_value:
                if existing_item.correct_source is None:
                    # No source in existing item, accept the correct answer match
                    best_match = existing_item
                    match_type = "correct_answer_match"
                    # Don't break here, continue looking for exact value match
                elif existing_item.correct_source is not None and rreplace(
                    existing_item.correct_source.strip(), ".", "", 1
                ) == rreplace(current_source_value.strip(), ".", "", 1):
                    # Both correct answer and correct source match
                    best_match = existing_item
                    match_type = "correct_answer_match"
                    break  # Exact match takes priority

        # Scenario C: current value and source are None/empty, copy from existing item
        # Only if current values match the existing item's values
        if (
            (
                current_value is None
                or current_value == ""
                or current_value == "none"
                or current_value == "None"
                or current_value == "null"
                or current_value == "Null"
            )
            and (
                current_source_value is None
                or current_source_value == ""
                or current_source_value == "none"
                or current_source_value == "None"
                or current_source_value == "null"
                or current_source_value == "Null"
            )
            and best_match is None
        ):  # Only use this if no better match found
            best_match = existing_item
            match_type = "copy_from_source"
            # Don't break here, continue looking for better matches

    return best_match, match_type


def _create_rating_item_from_match(
    rating_id: int,
    existing_item: RatingItem,
    match_type: str,
    current_value: any,
    user: str,
    session: SessionDep,
) -> RatingItem:
    """
    Create a new rating item based on the existing rating item and match type.

    Args:
        rating_id: Target rating ID
        existing_item: The existing rating item to copy from
        match_type: Type of match ("value_match", "correct_answer_match", "copy_from_source")
        current_value: Current generation's value for this key
        user: User creating the rating item
        session: Database session

    Returns:
        RatingItem: The newly created rating item
    """
    if match_type == "value_match":
        # Scenario A: Copy the rating item with all its properties
        return create_rating_item(
            rating_id=rating_id,
            key=existing_item.key,
            value=existing_item.value,
            user=user,
            accepted=existing_item.accepted,
            deny_reason=existing_item.deny_reason,
            comments=existing_item.comments,
            correct_answer=existing_item.correct_answer,
            created_from=f"auto_fill_from_rating_{existing_item.rating_id}",
            has_source=existing_item.has_source,
            correct_source=existing_item.correct_source,
            source=existing_item.source,
            session=session,
        )
    elif match_type == "correct_answer_match":
        # Scenario B: Set as accepted with current value
        return create_rating_item(
            rating_id=rating_id,
            key=existing_item.key,
            value=current_value,
            user=user,
            accepted=True,
            deny_reason=None,
            comments=existing_item.comments,
            correct_answer=existing_item.correct_answer,
            created_from=f"auto_fill_from_rating_{existing_item.rating_id}_correct_answer_match",
            has_source=existing_item.has_source,
            correct_source=existing_item.correct_source,
            source=existing_item.source,
            session=session,
        )
    else:  # match_type == "copy_from_source"
        # Scenario C: Current value is None/empty, handle based on existing item's target value

        # Get current source value from the generation response
        current_source_key = f"{existing_item.key}__source"
        rating = get_rating(rating_id, session)
        generation = session.get(Generation, rating.generation_id)
        current_response = get_generation(
            generation.id, session=session, return_copy=True
        ).result_parsed_raw
        current_source_value = current_response.get(current_source_key)

        # Determine target value and source based on existing item's acceptance
        if existing_item.accepted:
            target_value = existing_item.value
            target_source = existing_item.source
        else:
            target_value = existing_item.correct_answer
            target_source = existing_item.correct_source

        # Check if target value is also None or empty
        if (
            target_value is None
            or target_value == ""
            or target_value == "none"
            or target_value == "None"
            or target_value == "null"
            or target_value == "Null"
        ):
            # Both current and target values are empty, accept the current value
            return create_rating_item(
                rating_id=rating_id,
                key=existing_item.key,
                value=current_value,
                user=user,
                accepted=True,
                deny_reason=None,
                comments=existing_item.comments,
                correct_answer=None,
                created_from=f"auto_fill_from_rating_{existing_item.rating_id}_copy_from_source_empty",
                has_source=existing_item.has_source,
                correct_source=None,
                source=current_source_value,
                session=session,
            )
        else:
            # Target value is not empty, don't accept current empty value
            # Add target value as correct_answer and set deny_reason as "missing"
            return create_rating_item(
                rating_id=rating_id,
                key=existing_item.key,
                value=current_value,
                user=user,
                accepted=False,
                deny_reason="missing",
                comments=existing_item.comments,
                correct_answer=target_value,
                created_from=f"auto_fill_from_rating_{existing_item.rating_id}_copy_from_source_missing",
                has_source=existing_item.has_source,
                correct_source=target_source,
                source=current_source_value,
                session=session,
            )


def _create_mock_rating_item(
    rating_id: int, existing_item: RatingItem, match_type: str, current_value: any, user: str
) -> RatingItem:
    """
    Create a mock rating item for dry run mode.

    Args:
        rating_id: Target rating ID
        existing_item: The existing rating item to copy from
        match_type: Type of match ("value_match", "correct_answer_match", "copy_from_source")
        current_value: Current generation's value for this key
        user: User creating the rating item

    Returns:
        RatingItem: Mock rating item (not persisted to database)
    """
    if match_type == "value_match":
        return RatingItem(
            id=0,  # Mock ID
            rating_id=rating_id,
            key=existing_item.key,
            value=existing_item.value,
            user=user,
            revision=1,  # Mock revision
            accepted=existing_item.accepted,
            deny_reason=existing_item.deny_reason,
            comments=existing_item.comments,
            correct_answer=existing_item.correct_answer,
            created_from=f"auto_fill_from_rating_{existing_item.rating_id}",
            has_source=existing_item.has_source,
            correct_source=existing_item.correct_source,
            source=existing_item.source,
            created_at=datetime.utcnow(),
        )
    elif match_type == "correct_answer_match":
        return RatingItem(
            id=0,  # Mock ID
            rating_id=rating_id,
            key=existing_item.key,
            value=current_value,
            user=user,
            revision=1,  # Mock revision
            accepted=True,
            deny_reason=None,
            comments=existing_item.comments,
            correct_answer=existing_item.correct_answer,
            created_from=f"auto_fill_from_rating_{existing_item.rating_id}_correct_answer_match",
            has_source=existing_item.has_source,
            correct_source=existing_item.correct_source,
            source=existing_item.source,
            created_at=datetime.utcnow(),
        )
    else:  # match_type == "copy_from_source"
        # Determine target value based on existing item's acceptance
        if existing_item.accepted:
            target_value = existing_item.value
            target_source = existing_item.source
        else:
            target_value = existing_item.correct_answer
            target_source = existing_item.correct_source

        # Check if target value is also None or empty
        if target_value is None or target_value == "":
            # Both current and target values are empty, accept the current value
            return RatingItem(
                id=0,  # Mock ID
                rating_id=rating_id,
                key=existing_item.key,
                value=current_value,
                user=user,
                revision=1,  # Mock revision
                accepted=True,
                deny_reason=None,
                comments=existing_item.comments,
                correct_answer=None,
                created_from=f"auto_fill_from_rating_{existing_item.rating_id}_copy_from_source_empty",
                has_source=existing_item.has_source,
                correct_source=None,
                source=existing_item.source,
                created_at=datetime.utcnow(),
            )
        else:
            # Target value is not empty, don't accept current empty value
            return RatingItem(
                id=0,  # Mock ID
                rating_id=rating_id,
                key=existing_item.key,
                value=current_value,
                user=user,
                revision=1,  # Mock revision
                accepted=False,
                deny_reason="missing",
                comments=existing_item.comments,
                correct_answer=target_value,
                created_from=f"auto_fill_from_rating_{existing_item.rating_id}_copy_from_source_missing",
                has_source=existing_item.has_source,
                correct_source=target_source,
                source=existing_item.source,
                created_at=datetime.utcnow(),
            )


@router.post("/{rating_id}/auto-fill", response_model=list[RatingItem])
def auto_fill_rating_items(
    rating_id: int, user: str, session: SessionDep, dry_run: bool = False
) -> list[RatingItem]:
    """
    Auto-fill missing rating items by copying from other ratings with the same report and matching key/value pairs.

    This function implements three matching scenarios:
    1. Value match: Current value matches existing value (with source consideration)
    2. Correct answer match: Current value matches existing rating's correct_answer field
    3. Copy from source: Current value is empty, copy from existing item

    Args:
        rating_id: ID of the rating to auto-fill
        user: Username of the user performing the auto-fill
        session: Database session
        dry_run: If True, return what would be created without actually creating items

    Returns:
        list[RatingItem]: List of created (or mock) rating items

    Raises:
        HTTPException: 404 if rating not found, 500 for other errors
    """
    try:
        # Get missing keys and validate rating/generation/template
        missing_keys, generation, template = _get_missing_keys_for_rating(rating_id, session)

        if not missing_keys:
            return []  # No missing items to fill

        # Get responses from other ratings for the same report
        rating_to_response = _get_other_rating_responses(generation, session)

        if not rating_to_response:
            return []  # No other ratings found

        # Get the current generation's response
        current_response = get_generation(
            generation.id, session=session, return_copy=True
        ).result_parsed_raw
        other_rating_ids = list(rating_to_response.keys())

        added_items = []

        for missing_key in missing_keys:
            # Get the current generation's value for this key
            current_value = current_response.get(missing_key)
            current_source_value = current_response.get(f"{missing_key}__source")

            # Find matching rating items from other ratings
            existing_items = _find_matching_rating_items(missing_key, other_rating_ids, session)

            # Find the best match
            existing_item, match_type = _find_best_match(
                missing_key, current_value, current_source_value, existing_items, rating_to_response
            )

            if existing_item:
                if not dry_run:
                    # Create the actual rating item
                    new_item = _create_rating_item_from_match(
                        rating_id, existing_item, match_type, current_value, user, session
                    )
                    added_items.append(new_item)
                else:
                    # Create mock item for dry run
                    mock_item = _create_mock_rating_item(
                        rating_id, existing_item, match_type, current_value, user
                    )
                    added_items.append(mock_item)

        return added_items

    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error auto-filling rating items: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get(
    "/correct-answers/{report_id}/{template_id}/{key}", response_model=CorrectAnswersResponse
)
def get_correct_answers_by_key(
    report_id: int, template_id: int, key: str, session: SessionDep
) -> CorrectAnswersResponse:
    """Get all correct answers for a specific report, template, and key combination"""
    try:
        correct_answers = get_correct_answers_for_key(
            report_id=report_id, template_id=template_id, key=key, session=session
        )

        return CorrectAnswersResponse(
            report_id=report_id,
            template_id=template_id,
            key=key,
            correct_answers=correct_answers,
            total_count=len(correct_answers),
        )

    except Exception as e:
        logger.error(f"Error retrieving correct answers: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
