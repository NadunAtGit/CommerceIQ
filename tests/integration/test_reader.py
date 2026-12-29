"""Check what the assistant's database user can do, and what it cannot do."""

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import ProgrammingError

from commerceiq.database.models import Ticket
from commerceiq.database.orders import find_order, recent_orders
from commerceiq.database.reader import create_reader
from commerceiq.orchestration.handover import make_ticket_writer


@pytest.fixture
def reader(session):
    """Become a limited user that exists only inside this test."""
    connection = session.connection()
    create_reader(connection, "test_reader", "it's 100% secret")
    create_reader(connection, "test_reader", "a new password")  # again: no error
    session.execute(text("GRANT USAGE ON SCHEMA test_only TO test_reader"))
    session.execute(text("SET LOCAL ROLE test_reader"))
    return session


def test_the_reader_can_look_up_orders(reader):
    assert find_order(reader, customer_id=1, order_id="SS-ORD-2026-000001") is None
    assert recent_orders(reader, customer_id=1) == []


def test_the_reader_can_write_a_ticket(reader):
    write = make_ticket_writer(reader.connection(), customer_id=1)
    assert write("person", "Call me on 0771234567").startswith("SS-TCK-")
    reader.execute(text("RESET ROLE"))  # become the owner again, to look inside
    ticket = reader.scalar(select(Ticket))
    assert (ticket.customer_id, ticket.severity) == (1, "P4")
    assert ticket.question == "Call me on <phone>"


@pytest.mark.parametrize(
    "command",
    [
        "UPDATE orders SET status = 'Cancelled'",
        "DELETE FROM orders",
        "INSERT INTO products VALUES ('X', 'Fake', 1)",
        "DROP TABLE orders",
        "SELECT email FROM customers",
        "SELECT question FROM tickets",
        "DELETE FROM tickets",
    ],
)
def test_everything_else_is_forbidden(reader, command):
    with pytest.raises(ProgrammingError, match="permission denied|must be owner"):
        reader.execute(text(command))
