from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import create_app

CreateCustomer = Callable[..., dict[str, Any]]


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Cliente HTTP contra una SQLite en memoria, aislada por test."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        with testing_session() as session:
            yield session

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def create_customer(client: TestClient) -> CreateCustomer:
    def _create(name: str = "Juan Pérez", email: str = "juan@example.com") -> dict[str, Any]:
        response = client.post("/customers", json={"name": name, "email": email})
        assert response.status_code == 201, response.text
        body: dict[str, Any] = response.json()
        return body

    return _create
