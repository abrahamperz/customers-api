from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.models.customer import Customer, CustomerStatus
from app.seed import seed


def test_seed_creates_one_customer_per_status(session_factory: sessionmaker[Session]) -> None:
    with session_factory() as session:
        created = seed(session)
        statuses = sorted(session.scalars(select(Customer.status)).all())

    assert created == 3
    assert statuses == sorted(CustomerStatus)


def test_seed_is_idempotent(session_factory: sessionmaker[Session]) -> None:
    with session_factory() as session:
        seed(session)
        created_again = seed(session)
        total = len(session.scalars(select(Customer)).all())

    assert created_again == 0
    assert total == 3
