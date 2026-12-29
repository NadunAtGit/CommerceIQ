"""Check what the assistant's database user can do, and what it cannot do."""

from datetime import date

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import ProgrammingError

from commerceiq.database.models import Order, Refund, Ticket
from commerceiq.database.orders import find_order, recent_orders
from commerceiq.database.reader import create_reader
from commerceiq.orchestration.handover import make_ticket_writer

MINE = "SS-ORD-2026-000001"
THEIRS = "SS-ORD-2026-000002"
DAY = date(2026, 12, 1)


@pytest.fixture
def reader(session):
    """Become a limited user that exists only inside this test, as customer 1."""
    connection = session.connection()
    create_reader(connection, "test_reader", "it's 100% secret")
    create_reader(connection, "test_reader", "a new password")  # again: no error
    session.execute(text("GRANT USAGE ON SCHEMA test_only TO test_reader"))
    for number, customer_id in [(MINE, 1), (THEIRS, 2)]:
        order = Order(
            id=number, customer_id=customer_id, status="Placed", placed_on=DAY
        )
        session.add(order)
        session.flush()
        session.add(
            Refund(order_id=number, amount_lkr=1, status="Initiated", initiated_on=DAY)
        )
    session.flush()
    session.execute(text("SET LOCAL ROLE test_reader"))
    session.execute(text("SET LOCAL app.customer_id = '1'"))
    return session


def test_the_reader_can_look_up_orders(reader):
    assert find_order(reader, customer_id=1, order_id=MINE).order_id == MINE
    assert len(recent_orders(reader, customer_id=1)) == 1


@pytest.mark.parametrize("table", ["orders", "refunds"])
def test_a_query_without_a_filter_shows_only_my_rows(reader, table):
    count = text(f"SELECT count(*) FROM {table}")
    assert reader.scalar(count) == 1
    reader.execute(text("SET LOCAL app.customer_id = ''"))  # nobody is signed in
    assert reader.scalar(count) == 0


def test_a_ticket_for_another_customer_is_refused(reader):
    write = make_ticket_writer(reader.connection(), customer_id=2)
    with pytest.raises(ProgrammingError, match="row-level security"):
        write("person", "Help")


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
