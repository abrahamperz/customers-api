"""Excepciones de dominio. No conocen HTTP; se traducen a respuestas en app/api/errors.py."""


class DomainError(Exception):
    """Base para los errores de negocio."""


class CustomerNotFoundError(DomainError):
    def __init__(self, customer_id: int) -> None:
        self.customer_id = customer_id
        super().__init__(f"Customer {customer_id} not found")


class EmailAlreadyExistsError(DomainError):
    def __init__(self, email: str) -> None:
        self.email = email
        super().__init__(f"A customer with email '{email}' already exists")
