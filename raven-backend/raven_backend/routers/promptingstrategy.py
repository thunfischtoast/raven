from typing import Annotated

from fastapi import APIRouter, HTTPException, Query

from raven_backend.database import (
    SessionDep,
    create_prompting_strategy,
    delete_prompting_strategy,
    get_prompting_strategy,
    get_prompting_strategy_by_filename,
    read_prompting_strategies,
    update_prompting_strategy,
)
from raven_backend.models import PromptingStrategy
from raven_backend.utils.logging_config import setup_logger

router = APIRouter(prefix="/promptingstrategy", tags=["PromptingStrategy"])
logger = setup_logger(__name__)


@router.post("/", response_model=PromptingStrategy)
def create_strategy(strategy: PromptingStrategy, session: SessionDep):
    """Create a new prompting strategy"""
    try:
        return create_prompting_strategy(strategy, session)
    except Exception as e:
        logger.error(f"Error creating prompting strategy: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=list[PromptingStrategy])
def get_strategies(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
):
    """Get all prompting strategies with pagination"""
    try:
        return read_prompting_strategies(session, offset, limit)
    except Exception as e:
        logger.error(f"Error reading prompting strategies: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{strategy_id}", response_model=PromptingStrategy)
def get_strategy(strategy_id: int, session: SessionDep):
    """Get a prompting strategy by ID"""
    try:
        return get_prompting_strategy(strategy_id, session)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting prompting strategy {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/filename/{filename}", response_model=PromptingStrategy)
def get_strategy_by_filename(filename: str, session: SessionDep):
    """Get a prompting strategy by filename"""
    try:
        return get_prompting_strategy_by_filename(filename, session)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting prompting strategy by filename {filename}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{strategy_id}", response_model=PromptingStrategy)
def update_strategy(strategy_id: int, strategy_update: dict, session: SessionDep):
    """Update a prompting strategy"""
    try:
        return update_prompting_strategy(strategy_id, strategy_update, session)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error updating prompting strategy {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{strategy_id}")
def delete_strategy(strategy_id: int, session: SessionDep):
    """Delete a prompting strategy"""
    try:
        return delete_prompting_strategy(strategy_id, session)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error deleting prompting strategy {strategy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
