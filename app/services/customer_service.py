from collections.abc import Sequence

from sqlalchemy.exc import IntegrityError

from app.core.exceptions import CustomerNotFoundError, EmailAlreadyExistsError
from app.models.customer import Customer, CustomerStatus
from app.repositories.customer_repository import CustomerRepository
from app.schemas.customer import CustomerCreate


class CustomerService:
    """Reglas de negocio de clientes. Lanza excepciones de dominio, nunca HTTPException."""

    def __init__(self, repository: CustomerRepository) -> None:
        self._repository = repository

    def create(self, data: CustomerCreate) -> Customer:
        email = data.email.lower()
        if self._repository.get_by_email(email) is not None:
            raise EmailAlreadyExistsError(email)

        customer = Customer(name=data.name, email=email, status=CustomerStatus.PENDING)
        try:
            return self._repository.save(customer)
        except IntegrityError as exc:
            # Dos altas concurrentes con el mismo email: el índice único es la última defensa.
            raise EmailAlreadyExistsError(email) from exc

    def list(self, status: CustomerStatus | None = None) -> Sequence[Customer]:
        return self._repository.list(status)

    def get(self, customer_id: int) -> Customer:
        customer = self._repository.get(customer_id)
        if customer is None:
            raise CustomerNotFoundError(customer_id)
        return customer

    def update_status(self, customer_id: int, status: CustomerStatus) -> Customer:
        customer = self.get(customer_id)
        customer.status = status
        return self._repository.save(customer)
