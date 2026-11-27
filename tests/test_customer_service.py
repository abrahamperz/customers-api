from unittest.mock import create_autospec

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.exceptions import EmailAlreadyExistsError
from app.repositories.customer_repository import CustomerRepository
from app.schemas.customer import CustomerCreate
from app.services.customer_service import CustomerService


def test_create_maps_unique_violation_to_domain_error() -> None:
    """Alta concurrente con el mismo email: el índice único es la última defensa."""
    repository = create_autospec(CustomerRepository, instance=True)
    repository.get_by_email.return_value = None
    repository.save.side_effect = IntegrityError("INSERT", {}, Exception("unique violation"))
    service = CustomerService(repository)

    with pytest.raises(EmailAlreadyExistsError):
        service.create(CustomerCreate(name="Juan", email="juan@example.com"))
