"""Check payments and refunds: the rules of the tables, and who may see them."""

from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from commerceiq.database.models import Order, Payment, Refund
from commerceiq.database.orders import find_order

ORDER = "SS-ORD-2026-000001"
DAY = date(2026, 12, 1)
PAYMENT = {"method": "Card", "amount_lkr": 6900, "status": "Paid", "paid_on": DAY}
REFUND = {"amount_lkr": 900, "status": "Initiated", "initiated_on": DAY}


@pytest.fixture
def shop(session):
    """Customer 1 has one paid order, with one refund on its way."""
    session.add(Order(id=ORDER, customer_id=1, status="Delivered", placed_on=DAY))
    session.flush()
    session.add_all(
        [Payment(order_id=ORDER, **PAYMENT), Refund(order_id=ORDER, **REFUND)]
    )
    session.flush()
    return session


def test_the_owner_sees_the_payment_and_the_refund(shop):
    order = find_order(shop, customer_id=1, order_id=ORDER)
    assert [payment.method for payment in order.payments] == ["Card"]
    assert [refund.amount_lkr for refund in order.refunds] == [900]
    assert order.refunds[0].completed_on is None


def test_another_customer_sees_nothing(shop):
    assert find_order(shop, customer_id=2, order_id=ORDER) is None


@pytest.mark.parametrize(
    "bad_row",
    [
        Payment(order_id=ORDER, **(PAYMENT | {"method": "Bitcoin"})),
        Payment(order_id=ORDER, **(PAYMENT | {"paid_on": None})),
        Payment(order_id="SS-ORD-2026-999999", **PAYMENT),
        Refund(order_id=ORDER, **(REFUND | {"amount_lkr": 0})),
        Refund(order_id=ORDER, **(REFUND | {"status": "Completed"})),
    ],
    ids=["method", "paid without date", "no order", "zero refund", "no end date"],
)
def test_impossible_money_is_refused(shop, bad_row):
    shop.add(bad_row)
    with pytest.raises(IntegrityError):
        shop.flush()
