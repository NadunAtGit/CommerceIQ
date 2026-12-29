"""Check that customers can see their own orders, and only those."""

from datetime import date

import pytest

from commerceiq.database.models import Order, OrderItem, Product
from commerceiq.database.orders import find_order, recent_orders

MINE = "SS-ORD-2026-000001"
NEWER = "SS-ORD-2026-000002"
THEIRS = "SS-ORD-2026-000003"


@pytest.fixture
def shop(session):
    """Customer 1 has two orders, and customer 2 has one."""
    session.add(Product(id="SS-HA-503", name="Kettle", price_lkr=7500))
    session.flush()
    for order_id, customer_id, day in [(MINE, 1, 1), (NEWER, 1, 9), (THEIRS, 2, 5)]:
        item = OrderItem(product_id="SS-HA-503", quantity=2, unit_price_lkr=6900)
        session.add(
            Order(
                id=order_id,
                customer_id=customer_id,
                status="Placed",
                placed_on=date(2026, 12, day),
                items=[item],
            )
        )
    session.flush()
    return session


@pytest.mark.parametrize("typed", [MINE, f" {MINE.lower()} "])
def test_a_customer_finds_their_own_order(shop, typed):
    order = find_order(shop, customer_id=1, order_id=typed)
    assert order.order_id == MINE
    assert order.items[0].name == "Kettle"
    assert order.items[0].unit_price_lkr == 6900  # the old price, not today's


@pytest.mark.parametrize(
    "typed",
    [
        THEIRS,
        "SS-ORD-2026-999999",
        "' OR '1'='1",
        f"{THEIRS}' --",
        "'; DROP TABLE orders; --",
        "",
    ],
)
def test_everything_else_is_not_found(shop, typed):
    assert find_order(shop, customer_id=1, order_id=typed) is None
    assert find_order(shop, customer_id=2, order_id=THEIRS) is not None  # still there


def test_recent_orders_are_mine_and_newest_first(shop):
    assert [o.order_id for o in recent_orders(shop, customer_id=1)] == [NEWER, MINE]
    assert [o.order_id for o in recent_orders(shop, 1, limit=1)] == [NEWER]
    assert recent_orders(shop, customer_id=99) == []
