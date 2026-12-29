"""Check the rules of the tables on the real PostgreSQL. Nothing is kept."""

from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from commerceiq.database.models import Order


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
