import hashlib
import json
import os
import time
from datetime import datetime
from typing import Annotated, Optional

from fastapi import Depends
from sqlalchemy.engine.url import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload
from sqlmodel import Session, SQLModel, create_engine, func, select

from raven_backend.models import (
    AnalysisMatrixItem,
    AnalysisMatrixResponse,
    BackgroundTask,
    CorrectAnswerSource,
    Generation,
    GenerationByReportItem,
    GenerationFilters,
    GenerationMetadata,
    GenerationsByReportCriteria,
    GenerationsByReportResponse,
    GenerationsMetadataResponse,
    PromptingStrategy,
    Rating,
    RatingItem,
    ReportText,
    ReportTextCollection,
    ReportTextCollectionLink,
    ReportTextCollectionRead,
    ReportTextRead,
    TaskStatus,
    Template,
)
from raven_backend.utils.logging_config import setup_logger

# PostgreSQL connection configuration - password is required (no insecure default).
_password = os.getenv("POSTGRES_PASSWORD")
if not _password:
    raise RuntimeError("POSTGRES_PASSWORD is not set. Copy .env.example to .env and fill it in.")

db_params = {
    "drivername": "postgresql",
    "username": os.getenv("POSTGRES_USER", "postgres"),
    "password": _password,
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": os.getenv("POSTGRES_PORT", "5432"),
    "database": os.getenv("POSTGRES_DB", "raven"),
}

engine = create_engine(URL.create(**db_params))

logger = setup_logger(__name__)


def create_db_and_tables(engine_override=None):
    """Create database tables. Use engine_override for testing."""
    target_engine = engine_override or engine
    SQLModel.metadata.create_all(target_engine)


def get_session():
    with Session(engine) as session:
        yield session


SessionDep = Annotated[Session, Depends(get_session)]


class DuplicateHashError(Exception):
    pass


def create_generation(generation: Generation, session: Session) -> Generation:
    session.add(generation)
    try:
        session.commit()
        session.refresh(generation)
    except SQLAlchemyError as e:
        logger.error(f"Failed to commit generation to database: {str(e)}")
        session.rollback()
        raise
    return generation


def read_generations(
    session: Session,
    offset: int = 0,
    limit: int = 100,
) -> list[Generation]:
    generationes = session.exec(select(Generation).offset(offset).limit(limit)).all()
    return generationes


def read_generation(generation_id: int, session: Session, return_copy: bool = False) -> Generation:
    generation = session.get(Generation, generation_id)
    if not generation:
        raise FileNotFoundError("Generation not found")

    if return_copy:
        generation = generation.model_copy()

    generation.response = json.loads(generation.response)
    return generation


def delete_generation(generation_id: int, session: Session):
    generation = session.get(Generation, generation_id)
    if not generation:
        raise FileNotFoundError("Generation not found")
    session.delete(generation)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete generation from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def create_template_in_db(template: Template, session: Session) -> Template:
    session.add(template)
    try:
        session.commit()
        session.refresh(template)
    except SQLAlchemyError as e:
        logger.error(f"Failed to commit template to database: {str(e)}")
        session.rollback()
        raise
    return template


def read_template_from_db(template_id: int, session: Session) -> Template:
    template = session.get(Template, template_id)
    if not template:
        raise ValueError("Template not found")
    return template


def read_template_by_name(name: str, session: Session) -> Template:
    statement = select(Template).where(Template.name == name)
    template = session.exec(statement).first()
    if not template:
        raise ValueError(f"Template '{name}' not found")
    return template


def update_template(template_id: int, template_update: dict, session: Session) -> Template:
    template = session.get(Template, template_id)
    if not template:
        raise ValueError("Template not found")

    template.schema = template_update
    template.updated_at = datetime.utcnow()
    session.add(template)
    try:
        session.commit()
        session.refresh(template)
    except SQLAlchemyError as e:
        logger.error(f"Failed to update template in database: {str(e)}")
        session.rollback()
        raise
    return template


def delete_template_in_db(template_id: int, session: Session):
    template = session.get(Template, template_id)
    if not template:
        raise ValueError("Template not found")
    session.delete(template)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete template from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def read_templates_from_db(
    session: Session,
    offset: int = 0,
    limit: int = 100,
) -> list[Template]:
    templates = session.exec(select(Template).offset(offset).limit(limit)).all()
    return templates


def read_generations_metadata(
    session: Session,
    offset: int = 0,
    limit: int = 100,
    order_by_desc: bool = False,
    filters: Optional["GenerationFilters"] = None,
) -> GenerationsMetadataResponse:
    start_time = time.time()
    logger.debug(f"Starting read_generations_metadata with offset={offset}, limit={limit}")

    # Build the base query with eager loading
    statement = select(Generation).options(joinedload(Generation.ratings).joinedload(Rating.items))

    # Apply filters if provided
    if filters:
        if filters.provider:
            statement = statement.where(Generation.provider == filters.provider)
        if filters.model:
            statement = statement.where(Generation.model == filters.model)
        if filters.template_id:
            statement = statement.where(Generation.template_id == filters.template_id)
        if filters.prompting_strategy_id:
            statement = statement.where(
                Generation.prompting_strategy_id == filters.prompting_strategy_id
            )
        if filters.report_id:
            statement = statement.where(Generation.report_id == filters.report_id)
        if filters.created_after:
            statement = statement.where(Generation.created_at >= filters.created_after)
        if filters.created_before:
            statement = statement.where(Generation.created_at <= filters.created_before)

    # Apply sorting
    if filters and filters.sort_by and filters.sort_order != "natural":
        sort_column = None
        if filters.sort_by == "id":
            sort_column = Generation.id
        elif filters.sort_by == "provider":
            sort_column = Generation.provider
        elif filters.sort_by == "model":
            sort_column = Generation.model
        elif filters.sort_by == "report_id":
            sort_column = Generation.report_id
        elif filters.sort_by == "template_id":
            sort_column = Generation.template_id
        elif filters.sort_by == "prompting_strategy_id":
            sort_column = Generation.prompting_strategy_id
        elif filters.sort_by == "created_at":
            sort_column = Generation.created_at

        if sort_column is not None:
            if filters.sort_order == "asc":
                statement = statement.order_by(sort_column.asc())
            else:  # desc
                statement = statement.order_by(sort_column.desc())
        else:
            # Fallback to default sorting
            statement = statement.order_by(Generation.id.desc() if order_by_desc else Generation.id)
    else:
        # Default sorting (natural order or legacy order_by_desc)
        statement = statement.order_by(Generation.id.desc() if order_by_desc else Generation.id)

    # Execute query with eager loading
    query_exec_start = time.time()
    all_generations = session.exec(statement).unique().all()
    query_exec_time = time.time() - query_exec_start
    logger.debug(
        f"Query execution took {query_exec_time:.3f}s, returned {len(all_generations)} results"
    )

    # Process results
    processing_start = time.time()
    generation_metadata_list = []

    for generation in all_generations:
        # Check if this generation has any complete ratings using the loaded relationships
        has_complete = False

        for rating in generation.ratings:
            # Get the template to count required fields
            if not generation.template_id:
                continue

            template = session.get(Template, generation.template_id)
            if not template:
                continue

            # Count required fields in template, excluding fields with __source suffix
            properties = template.schema_model_json.get("properties", {})
            required_fields = len(
                [key for key in properties.keys() if not key.endswith("__source")]
            )

            # Get current item count from loaded relationship, counting only unique keys
            unique_keys = set(item.key for item in rating.items)
            item_count = len(unique_keys)

            if item_count > required_fields:
                expected_keys = [key for key in properties.keys() if not key.endswith("__source")]
                logger.warning(
                    f"The generation {generation.id} with rating {rating.id} has {item_count} rated items, but we only require {required_fields}. Extra keys: {[x.key for x in rating.items if x.key not in expected_keys]}"
                )

            if item_count == required_fields:
                has_complete = True
                break

        generation_metadata_list.append(
            GenerationMetadata(
                id=generation.id,
                provider=generation.provider,
                model=generation.model,
                report_id=generation.report_id,
                template_id=generation.template_id,
                prompting_strategy_id=generation.prompting_strategy_id,
                created_at=generation.created_at.isoformat(),
                has_complete_ratings=has_complete,
            )
        )

    processing_time = time.time() - processing_start
    logger.debug(f"Processing all generations took {processing_time:.3f}s")

    # Filter by completion status if requested
    filter_start = time.time()
    if filters and filters.only_incomplete:
        filtered_generations = [
            gen for gen in generation_metadata_list if not gen.has_complete_ratings
        ]
    else:
        filtered_generations = generation_metadata_list
    filter_time = time.time() - filter_start
    logger.debug(
        f"Filtering took {filter_time:.3f}s, {len(filtered_generations)} generations after filtering"
    )

    # Apply pagination in Python
    pagination_start = time.time()
    total = len(filtered_generations)
    paginated_generations = filtered_generations[offset : offset + limit]
    pagination_time = time.time() - pagination_start

    total_time = time.time() - start_time
    logger.debug(
        f"read_generations_metadata completed in {total_time:.3f}s (query={query_exec_time:.3f}s, processing={processing_time:.3f}s, filter={filter_time:.3f}s, pagination={pagination_time:.3f}s)"
    )

    return GenerationsMetadataResponse(
        total=total,
        count=len(paginated_generations),
        offset=offset,
        generations=paginated_generations,
    )


def create_rating(generation_id: int, session: Session) -> Rating:
    """Create a new Rating for a Generation"""
    # First verify the Generation exists
    generation = session.get(Generation, generation_id)
    if not generation:
        raise FileNotFoundError("Generation not found")

    rating = Rating(generation_id=generation_id)
    session.add(rating)
    try:
        session.commit()
        session.refresh(rating)
    except SQLAlchemyError as e:
        logger.error(f"Failed to create rating in database: {str(e)}")
        session.rollback()
        raise
    return rating


def get_rating_for_generation(generation_id: int, session: Session) -> Rating:
    """Get the Rating associated with a specific Generation"""
    statement = select(Rating).where(Rating.generation_id == generation_id)
    rating = session.exec(statement).first()
    if not rating:
        raise ValueError("Rating not found for this Generation")
    return rating


def create_rating_item(
    rating_id: int,
    key: str,
    value: str,
    session: Session,
    user: str,
    accepted: bool = True,
    deny_reason: str | None = None,
    comments: str | None = None,
    correct_answer: str | None = None,
    created_from: str = "manual",
    has_source: bool = False,
    correct_source: str | None = None,
    source: str | None = None,
) -> RatingItem:
    """Create a new RatingItem for a Rating"""
    # First verify the Rating exists
    rating = session.get(Rating, rating_id)
    if not rating:
        raise FileNotFoundError("Rating not found")

    # Get the next revision number using the model's method
    next_revision = RatingItem.get_next_revision(session, rating_id, key)

    rating_item = RatingItem(
        rating_id=rating_id,
        key=key,
        value=value,
        revision=next_revision,
        accepted=accepted,
        deny_reason=deny_reason,
        comments=comments,
        correct_answer=correct_answer,
        created_from=created_from,
        user=user,
        has_source=has_source,
        correct_source=correct_source,
        source=source,
    )
    session.add(rating_item)
    try:
        session.commit()
        session.refresh(rating_item)
    except SQLAlchemyError as e:
        logger.error(f"Failed to create rating item in database: {str(e)}")
        session.rollback()
        raise
    return (
        rating_item.model_copy()
    )  # we need to return a copy or else the model might be flushed early by SQLAlchemy


def get_rating_item(rating_id: int, key: str, session: Session) -> RatingItem:
    """Get a specific RatingItem by its Rating and key (latest revision only)"""
    statement = (
        select(RatingItem)
        .where(RatingItem.rating_id == rating_id, RatingItem.key == key)
        .order_by(RatingItem.revision.desc())
    )
    rating_item = session.exec(statement).first()
    if not rating_item:
        raise ValueError(f"RatingItem not found for Rating {rating_id} and key '{key}'")
    return rating_item


def get_rating_items(rating_id: int, session: Session) -> list[RatingItem]:
    """Get all RatingItems for a specific Rating (latest revision only for each key)"""
    # First verify the Rating exists
    rating = session.get(Rating, rating_id)
    if not rating:
        raise FileNotFoundError("Rating not found")

    # Subquery to get the maximum revision for each key
    from sqlalchemy import func

    latest_revisions = (
        select(RatingItem.key, func.max(RatingItem.revision).label("max_revision"))
        .where(RatingItem.rating_id == rating_id)
        .group_by(RatingItem.key)
        .subquery()
    )

    # Main query joining with the subquery to get only latest revisions
    statement = (
        select(RatingItem)
        .join(
            latest_revisions,
            (RatingItem.key == latest_revisions.c.key)
            & (RatingItem.revision == latest_revisions.c.max_revision),
        )
        .where(RatingItem.rating_id == rating_id)
    )

    rating_items = session.exec(statement).all()
    return rating_items


def get_rating(rating_id: int, session: Session) -> Rating:
    """Get a Rating by its ID"""
    rating = session.get(Rating, rating_id)
    if not rating:
        raise FileNotFoundError("Rating not found")
    return rating


def delete_rating(rating_id: int, session: Session):
    rating = session.get(Rating, rating_id)
    if not rating:
        raise FileNotFoundError("Rating not found")

    # First delete all associated rating items
    delete_rating_items_by_rating_id(rating_id, session)

    # Then delete the rating itself
    session.delete(rating)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete rating from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def delete_rating_items_by_rating_id(rating_id: int, session: Session):
    """Delete all RatingItems associated with a specific Rating ID"""
    statement = select(RatingItem).where(RatingItem.rating_id == rating_id)
    rating_items = session.exec(statement).all()

    for item in rating_items:
        session.delete(item)

    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete rating items from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def get_ratings_for_generation(generation_id: int, session: Session) -> list[Rating]:
    """Get all Ratings for a specific Generation"""
    # First verify the Generation exists
    generation = session.get(Generation, generation_id)
    if not generation:
        raise FileNotFoundError("Generation not found")

    statement = select(Rating).where(Rating.generation_id == generation_id)
    ratings = session.exec(statement).all()
    return ratings


def create_report_text(report: ReportText, session: Session) -> ReportText:
    """Create a new ReportText entry"""
    # Calculate hash if not provided
    if not report.hash:
        report.hash = hashlib.sha256(report.text.encode()).hexdigest()

    # Check if a report with this hash already exists
    statement = select(ReportText).where(ReportText.hash == report.hash)
    existing_report = session.exec(statement).first()
    if existing_report:
        raise DuplicateHashError(f"Report with hash {report.hash} already exists")

    session.add(report)
    try:
        session.commit()
        session.refresh(report)
    except SQLAlchemyError as e:
        logger.error(f"Failed to create report text in database: {str(e)}")
        session.rollback()
        raise
    return report


def get_report_text(report_id: int, session: Session) -> ReportTextRead:
    """Get a ReportText by its ID"""
    statement = (
        select(ReportText)
        .where(ReportText.id == report_id)
        .options(joinedload(ReportText.collections))
    )
    report = session.exec(statement).unique().first()
    if not report:
        raise FileNotFoundError("Report not found")

    return ReportTextRead.model_validate(report)


def read_report_texts(
    session: Session,
    offset: int = 0,
    limit: int = 100,
) -> tuple[list[ReportText], int]:
    """Get a list of ReportTexts with pagination and total count"""
    # Get total count
    total = session.exec(select(func.count(ReportText.id))).one()

    # Get paginated results
    statement = (
        select(ReportText).options(joinedload(ReportText.collections)).offset(offset).limit(limit)
    )
    reports = session.exec(statement).unique().all()
    return reports, total


def delete_report_text(report_id: int, session: Session):
    """Delete a ReportText by its ID"""
    report = session.get(ReportText, report_id)
    if not report:
        raise FileNotFoundError("Report text not found")

    session.delete(report)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete report text from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def create_report_collection(
    collection: ReportTextCollection, session: Session
) -> ReportTextCollection:
    """Create a new ReportTextCollection entry"""
    session.add(collection)
    try:
        session.commit()
        session.refresh(collection)
    except SQLAlchemyError as e:
        logger.error(f"Failed to create report collection in database: {str(e)}")
        session.rollback()
        raise
    return collection


def get_report_collection(collection_id: int, session: Session) -> ReportTextCollectionRead:
    """Get a ReportTextCollection by its ID"""
    statement = (
        select(ReportTextCollection)
        .where(ReportTextCollection.id == collection_id)
        .options(joinedload(ReportTextCollection.reports))
    )
    collection = session.exec(statement).unique().first()
    if not collection:
        raise FileNotFoundError("Report collection not found")

    return ReportTextCollectionRead.model_validate(collection)


def read_report_collections(
    session: Session,
    offset: int = 0,
    limit: int = 100,
) -> list[ReportTextCollection]:
    """Get a list of ReportTextCollections with pagination"""
    # First get all collections with their reports
    statement = (
        select(ReportTextCollection)
        .options(joinedload(ReportTextCollection.reports))
        .order_by(ReportTextCollection.id)
        .offset(offset)
        .limit(limit)
    )

    collections = session.exec(statement).unique().all()

    # Force load the relationships
    for collection in collections:
        # Load reports with their collections to ensure bidirectional relationship
        for report in collection.reports:
            session.refresh(report, attribute_names=["collections"])

    return collections


def delete_report_collection(collection_id: int, session: Session):
    """Delete a ReportTextCollection by its ID"""
    collection = session.get(ReportTextCollection, collection_id)
    if not collection:
        raise ValueError("Report collection not found")

    session.delete(collection)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete report collection from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def add_report_to_collection(collection_id: int, report_id: int, session: Session):
    """Add a report to a collection"""
    collection = session.get(ReportTextCollection, collection_id)
    if not collection:
        raise ValueError("Report collection not found")

    report = session.get(ReportText, report_id)
    if not report:
        raise ValueError("Report text not found")

    # Create the link
    link = ReportTextCollectionLink(collection_id=collection_id, report_id=report_id)
    session.add(link)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to add report to collection in database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def remove_report_from_collection(collection_id: int, report_id: int, session: Session):
    """Remove a report from a collection"""
    # Find the link
    statement = select(ReportTextCollectionLink).where(
        ReportTextCollectionLink.collection_id == collection_id,
        ReportTextCollectionLink.report_id == report_id,
    )
    link = session.exec(statement).first()
    if not link:
        raise ValueError("Report is not in this collection")

    session.delete(link)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to remove report from collection in database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def create_prompting_strategy(strategy: PromptingStrategy, session: Session) -> PromptingStrategy:
    """Create a new PromptingStrategy entry"""
    session.add(strategy)
    try:
        session.commit()
        session.refresh(strategy)
    except SQLAlchemyError as e:
        logger.error(f"Failed to create prompting strategy in database: {str(e)}")
        session.rollback()
        raise
    return strategy


def get_prompting_strategy(strategy_id: int, session: Session) -> PromptingStrategy:
    """Get a PromptingStrategy by its ID"""
    strategy = session.get(PromptingStrategy, strategy_id)
    if not strategy:
        raise FileNotFoundError("Prompting strategy not found")
    return strategy


def get_prompting_strategy_by_filename(filename: str, session: Session) -> PromptingStrategy:
    """Get a PromptingStrategy by its filename"""
    statement = select(PromptingStrategy).where(PromptingStrategy.filename == filename)
    strategy = session.exec(statement).first()
    if not strategy:
        raise ValueError(f"Prompting strategy with filename '{filename}' not found")
    return strategy


def read_prompting_strategies(
    session: Session,
    offset: int = 0,
    limit: int = 100,
) -> list[PromptingStrategy]:
    """Get a list of PromptingStrategies with pagination"""
    statement = select(PromptingStrategy).order_by(PromptingStrategy.id).offset(offset).limit(limit)
    strategies = session.exec(statement).all()
    return strategies


def update_prompting_strategy(
    strategy_id: int, strategy_update: dict, session: Session
) -> PromptingStrategy:
    """Update a PromptingStrategy"""
    strategy = session.get(PromptingStrategy, strategy_id)
    if not strategy:
        raise ValueError("Prompting strategy not found")

    # Update fields
    for field, value in strategy_update.items():
        if hasattr(strategy, field):
            setattr(strategy, field, value)

    session.add(strategy)
    try:
        session.commit()
        session.refresh(strategy)
    except SQLAlchemyError as e:
        logger.error(f"Failed to update prompting strategy in database: {str(e)}")
        session.rollback()
        raise
    return strategy


def delete_prompting_strategy(strategy_id: int, session: Session):
    """Delete a PromptingStrategy by its ID"""
    strategy = session.get(PromptingStrategy, strategy_id)
    if not strategy:
        raise ValueError("Prompting strategy not found")

    session.delete(strategy)
    try:
        session.commit()
    except SQLAlchemyError as e:
        logger.error(f"Failed to delete prompting strategy from raven_backend.database: {str(e)}")
        session.rollback()
        raise
    return {"ok": True}


def create_background_task(task: BackgroundTask, session: Session) -> BackgroundTask:
    """Create a new background task record"""
    session.add(task)
    try:
        session.commit()
        session.refresh(task)
    except SQLAlchemyError as e:
        logger.error(f"Failed to create background task in database: {str(e)}")
        session.rollback()
        raise
    return task


def get_background_task(task_id: str, session: Session) -> BackgroundTask:
    """Get a background task by ID"""
    task = session.get(BackgroundTask, task_id)
    if not task:
        raise ValueError("Background task not found")
    return task


def update_background_task(task_id: str, updates: dict, session: Session) -> BackgroundTask:
    """Update a background task"""
    task = session.get(BackgroundTask, task_id)
    if not task:
        raise ValueError("Background task not found")

    for field, value in updates.items():
        if hasattr(task, field):
            setattr(task, field, value)

    session.add(task)
    try:
        session.commit()
        session.refresh(task)
    except SQLAlchemyError as e:
        logger.error(f"Failed to update background task in database: {str(e)}")
        session.rollback()
        raise
    return task


def read_background_tasks(
    session: Session,
    offset: int = 0,
    limit: int = 100,
    status: TaskStatus | None = None,
) -> tuple[list[BackgroundTask], int]:
    """Get background tasks with optional status filter"""
    # Build query
    statement = select(BackgroundTask)

    if status:
        statement = statement.where(BackgroundTask.status == status)

    # Get total count
    count_statement = select(func.count(BackgroundTask.id))
    if status:
        count_statement = count_statement.where(BackgroundTask.status == status)
    total = session.exec(count_statement).one()

    # Get paginated results
    statement = statement.order_by(BackgroundTask.created_at.desc()).offset(offset).limit(limit)
    tasks = session.exec(statement).all()

    return tasks, total


def get_analysis_matrix(
    session: Session,
    comparison_type: str = "model",  # "model" or "strategy"
    template_id: int | None = None,
    provider: str | None = None,
    collection_id: int | None = None,
) -> AnalysisMatrixResponse:
    """
    Get a matrix comparing either models or prompting strategies against reports.
    Returns a 2D matrix where each cell contains generation info if it exists.
    """

    # Build base query for generations
    statement = select(Generation)

    # Add template filter if specified
    if template_id:
        statement = statement.where(Generation.template_id == template_id)

    # Add provider filter if specified
    if provider:
        statement = statement.where(Generation.provider == provider)

    # Add collection filter if specified
    if collection_id:
        statement = statement.join(
            ReportTextCollectionLink, Generation.report_id == ReportTextCollectionLink.report_id
        ).where(ReportTextCollectionLink.collection_id == collection_id)

    # Order by report_id and creation time (most recent first for each report/column combination)
    statement = statement.order_by(Generation.report_id, Generation.created_at.desc())

    generations = session.exec(statement).all()

    # Get unique reports - if collection is specified, get ALL reports from that collection
    if collection_id:
        # Get all report IDs from the specified collection
        collection_reports_statement = select(ReportTextCollectionLink.report_id).where(
            ReportTextCollectionLink.collection_id == collection_id
        )
        all_collection_reports = session.exec(collection_reports_statement).all()
        reports = sorted(list(set(all_collection_reports)))
    else:
        # Only get reports that have generations
        reports = sorted(list(set(gen.report_id for gen in generations if gen.report_id)))

    # Get columns based on comparison type from generations
    if comparison_type == "model":
        columns = sorted(list(set(gen.model for gen in generations if gen.model)))
    else:  # strategy
        columns = sorted(
            list(
                set(
                    str(gen.prompting_strategy_id)
                    for gen in generations
                    if gen.prompting_strategy_id
                )
            )
        )

    # Initialize matrix with empty cells for ALL report/column combinations
    matrix = {}
    for report_id in reports:
        matrix[str(report_id)] = {}
        for column in columns:
            matrix[str(report_id)][column] = AnalysisMatrixItem()

    # Fill matrix with generation data (keep only the most recent for each report/column combination)
    seen_combinations = set()

    for gen in generations:
        if not gen.report_id:
            continue

        # Determine the column value based on comparison type
        if comparison_type == "model":
            if not gen.model:
                continue
            column_value = gen.model
        else:  # strategy
            if not gen.prompting_strategy_id:
                continue
            column_value = str(gen.prompting_strategy_id)

        combination_key = (gen.report_id, column_value)
        if combination_key in seen_combinations:
            continue  # Skip older generations for this combination

        seen_combinations.add(combination_key)

        # Calculate if this generation has complete ratings
        has_complete_rating = False
        ratings = get_ratings_for_generation(gen.id, session)

        for rating in ratings:
            # Get the template to count required fields
            if not gen.template_id:
                continue

            template = session.get(Template, gen.template_id)
            if not template:
                continue

            # Count required fields in template, excluding fields with __source suffix
            properties = template.schema_model_json.get("properties", {})
            required_fields = len(
                [key for key in properties.keys() if not key.endswith("__source")]
            )

            # Get current item count from rating items, counting only unique keys
            rating_items = get_rating_items(rating.id, session)
            unique_keys = set(item.key for item in rating_items)
            item_count = len(unique_keys)

            if item_count > required_fields:
                expected_keys = [key for key in properties.keys() if not key.endswith("__source")]
                logger.warning(
                    f"The generation {gen.id} with rating {rating.id} has {item_count} rated items, but we only require {required_fields}. Extra keys: {[item.key for item in rating_items if item.key not in expected_keys]}"
                )

            if item_count == required_fields:
                has_complete_rating = True
                break

        # Only update the matrix cell if the report is in our reports list
        if gen.report_id in reports:
            matrix[str(gen.report_id)][column_value] = AnalysisMatrixItem(
                generation_id=gen.id,
                has_complete_rating=has_complete_rating,
                created_at=gen.created_at.isoformat(),
            )

    return AnalysisMatrixResponse(
        template=template_id,
        provider=provider,
        collection_id=collection_id,
        comparison_type=comparison_type,
        columns=columns,
        rows=reports,
        matrix=matrix,
    )


def get_correct_answers_for_key(
    report_id: int, template_id: int, key: str, session: Session
) -> list[CorrectAnswerSource]:
    """
    Get all correct answers for a specific report, template, and key combination.
    Correct answers come from:
    1. Accepted rating items (value field)
    2. Unaccepted rating items with correct_answer field
    """

    # Find all generations for this report with the specified template
    generations_stmt = select(Generation).where(
        Generation.report_id == report_id, Generation.template_id == template_id
    )
    generations = session.exec(generations_stmt).all()

    if not generations:
        return []

    # Get all ratings for these generations
    generation_ids = [gen.id for gen in generations]
    ratings_stmt = select(Rating).where(Rating.generation_id.in_(generation_ids))
    ratings = session.exec(ratings_stmt).all()

    if not ratings:
        return []

    # Get all rating items for these ratings with the specified key
    rating_ids = [rating.id for rating in ratings]

    # Get latest revision for each rating/key combination
    from sqlalchemy import func

    latest_revisions = (
        select(RatingItem.rating_id, func.max(RatingItem.revision).label("max_revision"))
        .where(RatingItem.rating_id.in_(rating_ids), RatingItem.key == key)
        .group_by(RatingItem.rating_id)
        .subquery()
    )

    # Get the actual rating items with latest revisions
    rating_items_stmt = (
        select(RatingItem)
        .join(
            latest_revisions,
            (RatingItem.rating_id == latest_revisions.c.rating_id)
            & (RatingItem.revision == latest_revisions.c.max_revision),
        )
        .where(RatingItem.key == key)
    )

    rating_items = session.exec(rating_items_stmt).all()

    # Build the correct answers list
    correct_answers = []

    for item in rating_items:
        # Find the corresponding rating and generation
        rating = next((r for r in ratings if r.id == item.rating_id), None)
        if not rating:
            continue

        generation = next((g for g in generations if g.id == rating.generation_id), None)
        if not generation:
            continue

        # Add accepted values as correct answers
        if item.accepted and item.value is not None:
            from raven_backend.models import CorrectAnswerSource

            correct_answers.append(
                CorrectAnswerSource(
                    rating_id=item.rating_id,
                    generation_id=rating.generation_id,
                    value=item.value,
                    source_type="accepted_value",
                    rating_item_id=item.id,
                    created_at=item.created_at,
                    comments=item.comments,
                )
            )

        # Add correct_answer from unaccepted items
        if not item.accepted and item.correct_answer is not None:
            from raven_backend.models import CorrectAnswerSource

            correct_answers.append(
                CorrectAnswerSource(
                    rating_id=item.rating_id,
                    generation_id=rating.generation_id,
                    value=item.correct_answer,
                    source_type="correct_answer",
                    rating_item_id=item.id,
                    created_at=item.created_at,
                    comments=item.comments,
                )
            )

    # Sort by creation date (most recent first)
    correct_answers.sort(key=lambda x: x.created_at, reverse=True)

    return correct_answers


def get_generations_by_report_criteria(
    session: Session,
    model: str,
    template_id: int,
    prompting_strategy_id: int,
    provider: str | None = None,
    collection_id: int | None = None,
) -> GenerationsByReportResponse:
    """
    Get generations for each report text given a model, template, and prompting strategy.
    Returns a dictionary with report_id as keys and generation data as values.
    """
    # Build query to get generations matching the criteria
    statement = select(Generation).where(
        Generation.model == model,
        Generation.template_id == template_id,
        Generation.prompting_strategy_id == prompting_strategy_id,
    )

    # Add provider filter if specified
    if provider:
        statement = statement.where(Generation.provider == provider)

    # Add collection filter if specified
    if collection_id:
        # Join with ReportTextCollectionLink to filter by collection
        statement = statement.join(
            ReportTextCollectionLink, Generation.report_id == ReportTextCollectionLink.report_id
        ).where(ReportTextCollectionLink.collection_id == collection_id)

    # Order by report_id and creation time (most recent first for each report)
    statement = statement.order_by(Generation.report_id, Generation.created_at.desc())

    generations = session.exec(statement).all()

    if not generations:
        return GenerationsByReportResponse(
            criteria=GenerationsByReportCriteria(
                model=model,
                template_id=template_id,
                prompting_strategy_id=prompting_strategy_id,
                provider=provider,
                collection_id=collection_id,
            ),
            total_reports=0,
            generations_by_report={},
        )

    result = {}
    seen_reports = set()

    for gen in generations:
        if gen.report_id and gen.report_id not in seen_reports:
            # Calculate rating statistics for this generation
            ratings = get_ratings_for_generation(gen.id, session)
            total_ratings = len(ratings)
            complete_ratings = 0

            for rating in ratings:
                # Get the template to count required fields
                template = session.get(Template, gen.template_id)
                if template:
                    required_fields = len(template.schema_model_json.get("properties", {}))
                    # Get current item count for this rating
                    item_count = len(get_rating_items(rating.id, session))
                    if item_count == required_fields:
                        complete_ratings += 1

            has_complete_rating = complete_ratings > 0

            result[str(gen.report_id)] = GenerationByReportItem(
                generation_id=gen.id,
                report_id=gen.report_id,
                provider=gen.provider,
                model=gen.model,
                template_id=gen.template_id,
                prompting_strategy_id=gen.prompting_strategy_id,
                created_at=gen.created_at.isoformat(),
                validation_success=gen.validation_success,
                total_duration=gen.total_duration,
                eval_duration=gen.eval_duration,
                total_ratings=total_ratings,
                complete_ratings=complete_ratings,
                has_complete_rating=has_complete_rating,
            )
            seen_reports.add(gen.report_id)

    return GenerationsByReportResponse(
        criteria=GenerationsByReportCriteria(
            model=model,
            template_id=template_id,
            prompting_strategy_id=prompting_strategy_id,
            provider=provider,
            collection_id=collection_id,
        ),
        total_reports=len(result),
        generations_by_report=result,
    )
