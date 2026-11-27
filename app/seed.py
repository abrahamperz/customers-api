"""Carga clientes de demo, uno por estado. Idempotente: no duplica si ya existen.

Uso: python -m app.seed
"""

import logging

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.models.customer import CustomerStatus
from app.repositories.customer_repository import CustomerRepository
from app.schemas.customer import CustomerCreate
from app.services.customer_service import CustomerService

logger = logging.getLogger(__name__)

DEMO_CUSTOMERS: list[tuple[str, str, CustomerStatus]] = [
    ("Ana Activa", "ana.activa@example.com", CustomerStatus.ACTIVE),
    ("Pedro Pendiente", "pedro.pendiente@example.com", CustomerStatus.PENDING),
    ("Beatriz Bloqueada", "beatriz.bloqueada@example.com", CustomerStatus.BLOCKED),
]


def seed(session: Session) -> int:
    """Crea los clientes de demo que falten y devuelve cuántos creó."""
    repository = CustomerRepository(session)
    service = CustomerService(repository)
    created = 0
    for name, email, status in DEMO_CUSTOMERS:
        if repository.get_by_email(email) is not None:
            continue
        customer = service.create(CustomerCreate(name=name, email=email))
        if status is not CustomerStatus.PENDING:
            service.update_status(customer.id, status)
        created += 1
    return created


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s [seed] %(message)s")
    with SessionLocal() as session:
        created = seed(session)
    logger.info("%d demo customers created", created)


if __name__ == "__main__":
    main()
