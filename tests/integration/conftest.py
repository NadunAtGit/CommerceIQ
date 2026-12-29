"""Tools that the integration tests share."""

import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect
from commerceiq.database.models import Base, Customer


@pytest.fixture
def session():
    """Give empty tables with two customers. Everything is removed afterwards."""
    try:
        connection = connect(Settings()).connect()
    except (OperationalError, ValueError):
        pytest.skip("Cannot use PostgreSQL. Is Docker on, and is the password in .env?")
    with connection, connection.begin() as transaction:
        connection.execute(text("CREATE SCHEMA test_only"))
        connection.execute(text("SET LOCAL search_path TO test_only"))
        Base.metadata.create_all(connection)
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            session.add_all(
                Customer(id=number, name="A", email=email, phone="0", city="Galle")
                for number, email in [(1, "a@example.com"), (2, "b@example.com")]
            )
            session.flush()
            yield session
        transaction.rollback()  # removes the test tables again
