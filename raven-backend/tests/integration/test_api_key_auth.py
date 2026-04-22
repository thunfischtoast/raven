"""Tests for the RAVEN_API_KEY bearer-token middleware.

Audit item 0.2. The middleware is a module-level closure over the
RAVEN_API_KEY env var, so these tests reload `raven_backend.main` after setting
the env var to exercise both the "auth on" and "auth off" paths.
"""

import importlib

import pytest
from fastapi.testclient import TestClient

import raven_backend.main


@pytest.fixture
def authed_client(monkeypatch):
    """Start the app with RAVEN_API_KEY set, yielding a TestClient and the key."""
    monkeypatch.setenv("RAVEN_API_KEY", "test-secret-key")
    reloaded = importlib.reload(raven_backend.main)
    try:
        with TestClient(reloaded.app) as client:
            yield client, "test-secret-key"
    finally:
        monkeypatch.delenv("RAVEN_API_KEY", raising=False)
        importlib.reload(raven_backend.main)


def test_exempt_paths_are_reachable_without_key(authed_client):
    """Root and /providers must stay reachable so the UI can load."""
    client, _key = authed_client
    for path in ("/", "/providers", "/docs", "/openapi.json"):
        r = client.get(path)
        assert r.status_code != 401, f"{path} was gated but shouldn't be"


def test_protected_path_rejects_missing_header(authed_client):
    client, _key = authed_client
    r = client.get("/generations/")
    assert r.status_code == 401
    assert "API key" in r.json()["detail"]


def test_protected_path_rejects_wrong_scheme(authed_client):
    client, key = authed_client
    r = client.get("/generations/", headers={"Authorization": f"Basic {key}"})
    assert r.status_code == 401


def test_protected_path_rejects_wrong_token(authed_client):
    client, _key = authed_client
    r = client.get("/generations/", headers={"Authorization": "Bearer wrong-token"})
    assert r.status_code == 401


def test_protected_path_accepts_correct_bearer(authed_client):
    """With the right key, the request passes the middleware (and may 500
    further down because this test uses the un-migrated in-memory app, but
    it must not be 401)."""
    client, key = authed_client
    r = client.get("/generations/", headers={"Authorization": f"Bearer {key}"})
    assert r.status_code != 401
