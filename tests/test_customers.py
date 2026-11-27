from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from tests.conftest import CreateCustomer


class TestCreateCustomer:
    def test_creates_customer_with_pending_status(self, client: TestClient) -> None:
        response = client.post(
            "/customers", json={"name": "Juan Pérez", "email": "juan@example.com"}
        )

        assert response.status_code == 201
        body = response.json()
        assert body["id"] > 0
        assert body["name"] == "Juan Pérez"
        assert body["email"] == "juan@example.com"
        assert body["status"] == "PENDING"
        datetime.fromisoformat(body["created_at"])

    def test_rejects_duplicate_email(
        self, client: TestClient, create_customer: CreateCustomer
    ) -> None:
        create_customer(email="juan@example.com")

        response = client.post(
            "/customers", json={"name": "Otro Juan", "email": "juan@example.com"}
        )

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_rejects_duplicate_email_case_insensitive(
        self, client: TestClient, create_customer: CreateCustomer
    ) -> None:
        create_customer(email="juan@example.com")

        response = client.post("/customers", json={"name": "Juan", "email": "JUAN@Example.com"})

        assert response.status_code == 409

    @pytest.mark.parametrize("email", ["no-es-un-email", "juan@", "@example.com", ""])
    def test_rejects_invalid_email(self, client: TestClient, email: str) -> None:
        response = client.post("/customers", json={"name": "Juan", "email": email})

        assert response.status_code == 422

    @pytest.mark.parametrize(
        "payload",
        [
            {"email": "juan@example.com"},
            {"name": "", "email": "juan@example.com"},
            {"name": "   ", "email": "juan@example.com"},
            {"name": "Juan"},
        ],
    )
    def test_rejects_missing_or_empty_fields(
        self, client: TestClient, payload: dict[str, str]
    ) -> None:
        response = client.post("/customers", json=payload)

        assert response.status_code == 422

    def test_rejects_client_supplied_status(self, client: TestClient) -> None:
        response = client.post(
            "/customers",
            json={"name": "Juan", "email": "juan@example.com", "status": "ACTIVE"},
        )

        assert response.status_code == 422


class TestListCustomers:
    def test_returns_empty_list(self, client: TestClient) -> None:
        response = client.get("/customers")

        assert response.status_code == 200
        assert response.json() == []

    def test_returns_all_customers(
        self, client: TestClient, create_customer: CreateCustomer
    ) -> None:
        create_customer(email="a@example.com")
        create_customer(email="b@example.com")

        response = client.get("/customers")

        assert response.status_code == 200
        assert [c["email"] for c in response.json()] == ["a@example.com", "b@example.com"]

    def test_filters_by_status(self, client: TestClient, create_customer: CreateCustomer) -> None:
        active = create_customer(email="a@example.com")
        create_customer(email="b@example.com")
        client.patch(f"/customers/{active['id']}/status", json={"status": "ACTIVE"})

        response = client.get("/customers", params={"status": "ACTIVE"})

        assert response.status_code == 200
        assert [c["id"] for c in response.json()] == [active["id"]]

    def test_rejects_invalid_status_filter(self, client: TestClient) -> None:
        response = client.get("/customers", params={"status": "DELETED"})

        assert response.status_code == 422


class TestGetCustomer:
    def test_returns_customer(self, client: TestClient, create_customer: CreateCustomer) -> None:
        created = create_customer()

        response = client.get(f"/customers/{created['id']}")

        assert response.status_code == 200
        assert response.json() == created

    def test_returns_404_for_missing_customer(self, client: TestClient) -> None:
        response = client.get("/customers/999")

        assert response.status_code == 404
        assert response.json() == {"detail": "Customer 999 not found"}

    def test_rejects_non_positive_id(self, client: TestClient) -> None:
        response = client.get("/customers/0")

        assert response.status_code == 422


class TestUpdateCustomerStatus:
    @pytest.mark.parametrize("new_status", ["ACTIVE", "BLOCKED", "PENDING"])
    def test_updates_status(
        self, client: TestClient, create_customer: CreateCustomer, new_status: str
    ) -> None:
        created = create_customer()

        response = client.patch(f"/customers/{created['id']}/status", json={"status": new_status})

        assert response.status_code == 200
        assert response.json()["status"] == new_status
        assert client.get(f"/customers/{created['id']}").json()["status"] == new_status

    @pytest.mark.parametrize("new_status", ["DELETED", "active", "", None])
    def test_rejects_invalid_status(
        self, client: TestClient, create_customer: CreateCustomer, new_status: str | None
    ) -> None:
        created = create_customer()

        response = client.patch(f"/customers/{created['id']}/status", json={"status": new_status})

        assert response.status_code == 422
        assert client.get(f"/customers/{created['id']}").json()["status"] == "PENDING"

    def test_returns_404_for_missing_customer(self, client: TestClient) -> None:
        response = client.patch("/customers/999/status", json={"status": "ACTIVE"})

        assert response.status_code == 404
