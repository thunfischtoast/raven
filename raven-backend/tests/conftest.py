import os
import sys
from collections.abc import Generator

import pytest
import respx
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy.engine import URL
from sqlmodel import Session, SQLModel, create_engine

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Load .env BEFORE importing raven_backend.database, which now fails fast if
# POSTGRES_PASSWORD is missing.  Go up: conftest -> tests -> raven-backend -> worktree-root -> workspace-root
workspace_root = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../..")
)
env_file = os.path.join(workspace_root, ".env")
if os.path.exists(env_file):
    load_dotenv(env_file)
else:
    load_dotenv()  # Fall back to default search

from raven_backend.database import get_session  # noqa: E402 - must come after load_dotenv
from raven_backend.main import app  # noqa: E402

TEST_DB_PARAMS = {
    "drivername": "postgresql",
    "username": os.getenv("POSTGRES_TEST_USER", os.getenv("POSTGRES_USER", "test_user")),
    "password": os.getenv(
        "POSTGRES_TEST_PASSWORD", os.getenv("POSTGRES_PASSWORD", "test_password")
    ),
    "host": os.getenv("POSTGRES_TEST_HOST", os.getenv("POSTGRES_HOST", "127.0.0.1")),
    "port": os.getenv("POSTGRES_TEST_PORT", os.getenv("POSTGRES_PORT", "5432")),
    "database": os.getenv("POSTGRES_TEST_DB", "test_database"),
}


def _alembic_config_for(url: URL) -> Config:
    """Return an Alembic Config pointed at the given URL, independent of alembic.ini."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = Config(os.path.join(backend_dir, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(backend_dir, "alembic"))
    # Render the URL with password visible (not masked)
    url_str = url.render_as_string(hide_password=False)
    cfg.set_main_option("sqlalchemy.url", url_str)
    return cfg


@pytest.fixture(scope="session")
def test_engine():
    url = URL.create(**TEST_DB_PARAMS)
    engine = create_engine(url)
    return engine


@pytest.fixture(scope="function")
def test_session(test_engine) -> Generator[Session, None, None]:
    url = test_engine.url
    cfg = _alembic_config_for(url)

    # Migrate schema to head (source of truth == Alembic, not SQLModel metadata)
    # Dispose of any pooled connections before running alembic
    test_engine.dispose()

    # Drop all tables to ensure clean state
    SQLModel.metadata.drop_all(test_engine)

    # Stamp the database to the base revision (no migration history yet)
    command.stamp(cfg, "base")

    # Now upgrade to head
    command.upgrade(cfg, "head")

    try:
        with Session(test_engine) as session:
            yield session
    finally:
        # Tear down by dropping everything - alembic downgrade is too slow
        # for per-function cleanup. This is consistent with the prior behavior.
        SQLModel.metadata.drop_all(test_engine)


@pytest.fixture(scope="function")
def client(test_session: Session) -> Generator[TestClient, None, None]:
    def get_test_session():
        return test_session

    app.dependency_overrides[get_session] = get_test_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def respx_mock() -> Generator[respx.MockRouter, None, None]:
    """Intercept all HTTP calls to LLM providers.

    Unmocked requests raise. Tests that expect to hit the network should
    declare routes on this fixture first.
    """
    with respx.mock(assert_all_called=False, assert_all_mocked=True) as router:
        yield router


@pytest.fixture
def sample_report_data():
    return {
        "text": "Patient shows signs of improvement. No abnormalities detected.",
        "hash": "sample_hash_123",
        "patient_id": "PAT001",
        "modality": "CT",
        "report_number_day": 1,
    }


@pytest.fixture
def sample_collection_data():
    return {"name": "Test Collection", "is_public": True}


@pytest.fixture
def created_report(client: TestClient, sample_report_data):
    response = client.post("/reports/", json=sample_report_data)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def created_collection(client: TestClient, sample_collection_data):
    response = client.post("/reports/collections/", json=sample_collection_data)
    assert response.status_code == 200
    return response.json()
