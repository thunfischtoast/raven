"""Env-gated test-reset router. Only mounted when ENV=e2e.

Used by the Playwright E2E suite to wipe + re-seed the database before
each run. Never mounted in dev/prod.
"""

import os

from alembic import command
from alembic.config import Config
from fastapi import APIRouter
from sqlmodel import SQLModel, create_engine

router = APIRouter(prefix="/test", tags=["test"])


def _db_url() -> str:
    """Build the DB URL; fails loudly if POSTGRES_PASSWORD is not set."""
    password = os.getenv("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError(
            "POSTGRES_PASSWORD is not set. Copy .env.example to .env and fill it in."
        )
    return (
        f"postgresql://{os.getenv('POSTGRES_USER', 'postgres')}:{password}"
        f"@{os.getenv('POSTGRES_HOST', '127.0.0.1')}:{os.getenv('POSTGRES_PORT', '5432')}"
        f"/{os.getenv('POSTGRES_DB', 'raven')}"
    )


def _alembic_config() -> Config:
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    cfg = Config(os.path.join(here, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(here, "alembic"))
    cfg.set_main_option("sqlalchemy.url", _db_url())
    return cfg


@router.post("/reset")
def reset_database():
    """Drop and recreate the schema. E2E only.

    Uses SQLModel.metadata.drop_all + alembic upgrade head to avoid
    issues with unnamed FK constraints in alembic downgrade scripts.
    """
    engine = create_engine(_db_url())
    try:
        SQLModel.metadata.drop_all(engine)
        cfg = _alembic_config()
        command.stamp(cfg, "base")
        command.upgrade(cfg, "head")
    finally:
        engine.dispose()
    return {"ok": True}
