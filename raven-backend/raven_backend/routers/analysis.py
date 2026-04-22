from fastapi import APIRouter, HTTPException

from raven_backend.database import (
    SessionDep,
    get_analysis_matrix,
    get_generations_by_report_criteria,
)
from raven_backend.models import AnalysisMatrixResponse, GenerationsByReportResponse
from raven_backend.utils.logging_config import setup_logger

router = APIRouter(prefix="/analysis", tags=["Analysis"])
logger = setup_logger(__name__)


@router.get("/generations-by-report")
def get_generations_by_report(
    session: SessionDep,
    model: str,
    template_id_id: int,
    prompting_strategy_id: int,
    provider: str | None = None,
    collection_id: int | None = None,
) -> GenerationsByReportResponse:
    """
    Return generations for each report text given a model, template, and prompting strategy.
    Returns a JSON object with report_id as keys and generation data as values.
    """
    result = get_generations_by_report_criteria(
        session=session,
        model=model,
        template_id=template_id_id,
        prompting_strategy_id=prompting_strategy_id,
        provider=provider,
        collection_id=collection_id,
    )

    if result.total_reports == 0:
        raise HTTPException(
            status_code=404, detail="No generations found for the specified criteria"
        )

    return result


@router.get("/matrix")
def get_analysis_matrix_endpoint(
    session: SessionDep,
    comparison_type: str = "model",  # "model" or "strategy"
    template_id: int | None = None,
    provider: str | None = None,
    collection_id: int | None = None,
) -> AnalysisMatrixResponse:
    """
    Return a 2D matrix comparing either models or prompting strategies against reports.
    Each cell contains the generation ID (if exists) and whether it has complete ratings.
    """
    if comparison_type not in ["model", "strategy"]:
        raise HTTPException(
            status_code=400, detail="comparison_type must be either 'model' or 'strategy'"
        )

    result = get_analysis_matrix(
        session=session,
        comparison_type=comparison_type,
        template_id=template_id,
        provider=provider,
        collection_id=collection_id,
    )

    if not result.columns or not result.rows:
        raise HTTPException(status_code=404, detail="No data found for the specified criteria")

    return result
