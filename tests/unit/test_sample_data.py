"""Check that the invented orders make sense, without a database."""

from types import SimpleNamespace

from commerceiq.database.models import ORDER_STATUSES, Product
from commerceiq.database.sample_data import (
    SEED_DAY,
    make_customers,
    make_orders,
    make_payments,
    make_refunds,
    read_products,
)

PRODUCTS = [
    Product(id=f"SS-EL-{number}", name="Phone", price_lkr=100) for number in range(5)
]


def test_products_come_from_the_catalogue_text():
    row = "Product ID: SS-HA-503; Product: Kettle; Price (LKR): 6,900; Weight (kg): 1"
    [product] = read_products([SimpleNamespace(text=f"Table INDEX\n{row}\n{row}")])
    assert (product.id, product.name, product.price_lkr) == (
        "SS-HA-503",
        "Kettle",
        6900,
    )


def test_the_same_input_gives_the_same_orders():
    first, second = (make_orders(make_customers(), PRODUCTS) for _ in range(2))
    assert [(o.id, o.status, o.customer_id) for o in first] == [
        (o.id, o.status, o.customer_id) for o in second
    ]


def test_every_order_makes_sense():
    orders = make_orders(make_customers(), PRODUCTS)
    assert len({order.id for order in orders}) == 60
    for order in orders:
        assert order.status in ORDER_STATUSES
        assert (order.delivered_on is not None) == (order.status == "Delivered")
        assert order.delivered_on is None or order.tracking_number
        assert order.items


def test_money_only_goes_back_when_it_was_paid():
    orders = make_orders(make_customers(), PRODUCTS)
    payments = make_payments(orders)
    paid = {p.order_id: p.amount_lkr for p in payments if p.status == "Paid"}
    refunds = make_refunds(orders, payments)
    assert len(payments) == len(orders)
    assert {refund.status for refund in refunds} == {"Initiated", "Completed"}
    for refund in refunds:
        assert 0 < refund.amount_lkr <= paid[refund.order_id]
        assert refund.initiated_on <= (refund.completed_on or SEED_DAY) <= SEED_DAY
