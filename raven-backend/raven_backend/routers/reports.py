from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from raven_backend.database import (
    DuplicateHashError,
    SessionDep,
    add_report_to_collection,
    create_report_collection,
    create_report_text,
    delete_report_collection,
    delete_report_text,
    get_report_collection,
    get_report_text,
    read_report_collections,
    read_report_texts,
    remove_report_from_collection,
)
from raven_backend.models import (
    PaginatedReportResponse,
    ReportText,
    ReportTextCollection,
    ReportTextCollectionRead,
    ReportTextRead,
)
from raven_backend.utils.logging_config import setup_logger

router = APIRouter(prefix="/reports", tags=["Reports"])
logger = setup_logger(__name__)


@router.post("/", response_model=ReportText)
def create_report(report: ReportText, session: SessionDep) -> ReportText:
    """Create a new report text"""
    try:
        return create_report_text(report, session)
    except DuplicateHashError:
        raise HTTPException(status_code=409, detail="Report with hash already exists")


@router.get("/{report_id}", response_model=ReportTextRead)
def get_report(report_id: int, session: SessionDep) -> ReportTextRead:
    """Get a report text by ID"""
    try:
        return get_report_text(report_id, session)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report not found")


@router.get("/", response_model=PaginatedReportResponse)
def list_reports(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> PaginatedReportResponse:
    """List all report texts with pagination"""
    if offset < 0:
        # offset must not be negative
        raise HTTPException(status_code=422, detail="Offset must not be negative")

    reports, total = read_report_texts(session, offset, limit)
    return PaginatedReportResponse(total=total, count=len(reports), offset=offset, items=reports)


@router.delete("/{report_id}")
def delete_report(report_id: int, session: SessionDep) -> dict:
    """Delete a report text by ID"""
    try:
        return delete_report_text(report_id, session)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Report not found")


# Collection endpoints
@router.post("/collections/", response_model=ReportTextCollection)
def create_collection(
    collection: ReportTextCollection, session: SessionDep
) -> ReportTextCollection:
    """Create a new report collection"""
    return create_report_collection(collection, session)


@router.get("/collections/{collection_id}", response_model=ReportTextCollectionRead)
def get_collection(collection_id: int, session: SessionDep) -> ReportTextCollection:
    """Get a report collection by ID"""
    try:
        return get_report_collection(collection_id, session)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Collection not found")


@router.get("/collections/", response_model=list[ReportTextCollectionRead])
def list_collections(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> list[ReportTextCollection]:
    """List all report collections with pagination"""
    return read_report_collections(session, offset, limit)


@router.delete("/collections/{collection_id}")
def delete_collection(collection_id: int, session: SessionDep) -> dict:
    """Delete a report collection by ID"""
    return delete_report_collection(collection_id, session)


@router.post("/collections/{collection_id}/reports/{report_id}")
def add_to_collection(collection_id: int, report_id: int, session: SessionDep) -> dict:
    """Add a report to a collection"""
    return add_report_to_collection(collection_id, report_id, session)


@router.delete("/collections/{collection_id}/reports/{report_id}")
def remove_from_collection(collection_id: int, report_id: int, session: SessionDep) -> dict:
    """Remove a report from a collection"""
    return remove_report_from_collection(collection_id, report_id, session)
