from collections.abc import Callable, Iterator
from contextlib import ExitStack
from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.security import API_KEY_HEADER
from app.core.config import Settings, get_settings
from app.db.base import Base
from app.db.session import get_db
from app.main import create_app

TEST_API_KEY = "test-api-key"

CreateCustomer = Callable[..., dict[str, Any]]
MakeClient = Callable[..., TestClient]


@pytest.fixture
def session_factory() -> Iterator[sessionmaker[Session]]:
    """SQLite en memoria, aislada por test."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def make_client(session_factory: sessionmaker[Session]) -> Iterator[MakeClient]:
    """Fábrica de clientes HTTP autenticados; acepta overrides de Settings."""

    def override_get_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    with ExitStack() as stack:

        def _make(**overrides: Any) -> TestClient:
            # Límite alto por defecto para que el rate limit no interfiera con el resto de tests.
            settings = Settings(
                **{"api_key": SecretStr(TEST_API_KEY), "rate_limit_requests": 1000, **overrides}
            )
            app = create_app(settings)
            app.dependency_overrides[get_db] = override_get_db
            app.dependency_overrides[get_settings] = lambda: settings
            return stack.enter_context(TestClient(app, headers={API_KEY_HEADER: TEST_API_KEY}))

        yield _make


@pytest.fixture
def client(make_client: MakeClient) -> TestClient:
    return make_client()


@pytest.fixture
def create_customer(client: TestClient) -> CreateCustomer:
    def _create(name: str = "Juan Pérez", email: str = "juan@example.com") -> dict[str, Any]:
        response = client.post("/customers", json={"name": name, "email": email})
        assert response.status_code == 201, response.text
        body: dict[str, Any] = response.json()
        return body

    return _create
