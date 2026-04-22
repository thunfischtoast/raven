"""Integration tests for the env-gated /test/reset endpoint.

The router is only mounted when ENV=e2e. These tests set the env var
for the duration of the test via monkeypatch and re-import main.
"""

import importlib

from fastapi.testclient import TestClient


def test_reset_endpoint_not_mounted_without_env(client):
    response = client.post("/test/reset")
    assert response.status_code == 404


def test_reset_endpoint_mounted_with_env_e2e(test_session, monkeypatch):
    monkeypatch.setenv("ENV", "e2e")
    # Point the reset endpoint at the test DB so it doesn't touch dev/prod data
    monkeypatch.setenv("POSTGRES_DB", "test_database")
    monkeypatch.setenv("POSTGRES_HOST", "127.0.0.1")
    monkeypatch.setenv("POSTGRES_PORT", "5432")

    import raven_backend.main as main_mod

    importlib.reload(main_mod)

    from raven_backend.database import get_session

    def get_test_session():
        return test_session

    main_mod.app.dependency_overrides[get_session] = get_test_session

    with TestClient(main_mod.app) as c:
        resp = c.post("/test/reset")
        assert resp.status_code == 200
        assert resp.json().get("ok") is True

    main_mod.app.dependency_overrides.clear()
