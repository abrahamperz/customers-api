import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.security import API_KEY_HEADER
from app.core.config import Settings, get_settings

PROTECTED_REQUESTS = [
    ("POST", "/customers"),
    ("GET", "/customers"),
    ("GET", "/customers/1"),
    ("PATCH", "/customers/1/status"),
]


@pytest.mark.parametrize(("method", "path"), PROTECTED_REQUESTS)
def test_rejects_missing_api_key(client: TestClient, method: str, path: str) -> None:
    del client.headers[API_KEY_HEADER]

    response = client.request(method, path, json={})

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid or missing API key"}
    assert response.headers["WWW-Authenticate"] == API_KEY_HEADER


@pytest.mark.parametrize(("method", "path"), PROTECTED_REQUESTS)
def test_rejects_wrong_api_key(client: TestClient, method: str, path: str) -> None:
    response = client.request(method, path, json={}, headers={API_KEY_HEADER: "wrong-key"})

    assert response.status_code == 401


def test_fails_closed_when_api_key_not_configured(client: TestClient) -> None:
    app = client.app
    assert isinstance(app, FastAPI)
    app.dependency_overrides[get_settings] = lambda: Settings(api_key=None)

    response = client.get("/customers")

    assert response.status_code == 503


def test_health_is_public(client: TestClient) -> None:
    del client.headers[API_KEY_HEADER]

    response = client.get("/health")

    assert response.status_code == 200
