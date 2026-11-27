from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.customer import Customer, CustomerStatus


class CustomerRepository:
    """Acceso a datos de clientes. Sin reglas de negocio."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, customer_id: int) -> Customer | None:
        return self._session.get(Customer, customer_id)

    def get_by_email(self, email: str) -> Customer | None:
        return self._session.scalars(select(Customer).where(Customer.email == email)).first()

    def list(self, status: CustomerStatus | None = None) -> Sequence[Customer]:
        query = select(Customer).order_by(Customer.id)
        if status is not None:
            query = query.where(Customer.status == status)
        return self._session.scalars(query).all()

    def save(self, customer: Customer) -> Customer:
        self._session.add(customer)
        try:
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise
        self._session.refresh(customer)
        return customer
