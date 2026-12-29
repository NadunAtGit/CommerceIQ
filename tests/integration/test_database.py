"""Check the rules of the tables on the real PostgreSQL. Nothing is kept."""

from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect
from commerceiq.database.models import Base, Customer, Order


@pytest.fixture
def session():
    try:
        connection = connect(Settings()).connect()
    except (OperationalError, ValueError):
        pytest.skip("Cannot use PostgreSQL. Is Docker on, and is the password in .env?")
    with connection, connection.begin() as transaction:
        connection.execute(text("CREATE SCHEMA test_only"))
        connection.execute(text("SET LOCAL search_path TO test_only"))
        Base.metadata.create_all(connection)
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            session.add(
                Customer(id=1, name="A", email="a@example.com", phone="0", city="Galle")
            )
            session.flush()
            yield session
        transaction.rollback()  # removes the test tables again


def make_order(**changes) -> Order:
    values = {"id": "SS-ORD-2026-000001", "customer_id": 1, "status": "Placed"}
    return Order(placed_on=date(2026, 12, 1), **(values | changes))


def test_a_good_order_is_saved(session):
    session.add(make_order())
    session.flush()
    assert session.get(Order, "SS-ORD-2026-000001").status == "Placed"


@pytest.mark.parametrize(
    "mistake", [{"customer_id": 99}, {"status": "Lost"}, {"customer_id": None}]
)
def test_a_bad_order_is_refused(session, mistake):
    session.add(make_order(**mistake))
    with pytest.raises(IntegrityError):
        session.flush()
