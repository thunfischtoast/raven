from typing import Annotated, Any

from fastapi import APIRouter, Body, Query

from raven_backend.database import (
    SessionDep,
    create_template_in_db,
    delete_template_in_db,
    read_template_from_db,
    read_templates_from_db,
)
from raven_backend.models import Template
from raven_backend.utils.logging_config import setup_logger

router = APIRouter(prefix="/template", tags=["Templates"])
logger = setup_logger(__name__)


@router.post("/", response_model=Template)
def create_template(session: SessionDep, template: Any = Body(None)) -> Template:
    """Create a new template"""
    _template = Template(name=template["name"], schema_model_json=template["model_schema"])

    return create_template_in_db(_template, session)


@router.get("/{template_id}", response_model=Template)
def get_template(template_id: int, session: SessionDep) -> Template:
    """Get a template by ID"""
    return read_template_from_db(template_id, session)


@router.get("s/", response_model=list[Template])
def list_templates(
    session: SessionDep,
    offset: int = 0,
    limit: Annotated[int, Query(le=100)] = 100,
) -> list[Template]:
    """List all templates with pagination"""
    return read_templates_from_db(session, offset, limit)


@router.delete("/{template_id}")
def delete_template(template_id: int, session: SessionDep) -> dict:
    """Delete a template by ID"""
    return delete_template_in_db(template_id, session)
