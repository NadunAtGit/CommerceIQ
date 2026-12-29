"""Invent customers and orders. The products come from the real catalogues."""

import random
import re
from datetime import date, timedelta

from commerceiq.database.models import (
    PAYMENT_METHODS,
    Customer,
    Order,
    OrderItem,
    Payment,
    Product,
    Refund,
)
from commerceiq.ingestion.models import SearchChunk

SEED_DAY = date(2026, 12, 29)  # a fixed "today", so the data never changes
PEOPLE = [
    ("Amaya Perera", "Colombo"),
    ("Dinesh Fernando", "Kandy"),
    ("Fathima Rizwan", "Galle"),
    ("Kavindu Silva", "Negombo"),
    ("Malini Jayasuriya", "Jaffna"),
    ("Nuwan Bandara", "Kurunegala"),
    ("Priya Selvam", "Batticaloa"),
    ("Ruwan Dissanayake", "Matara"),
    ("Sanduni Wijesinghe", "Panadura"),
    ("Tharindu Gunawardena", "Colombo"),
]
ORDER_COUNT = 60
CATALOGUE_ROW = re.compile(
    r"Product ID: (SS-\w+-\d+); (?:Product|Item): ([^;]+); Price \(LKR\): ([\d,]+)"
)


def read_products(chunks: list[SearchChunk]) -> list[Product]:
    """Read every product with a price from the catalogue tables."""
    found = {}
    for chunk in chunks:
        for product_id, name, price in CATALOGUE_ROW.findall(chunk.text):
            found[product_id] = (name.strip(), int(price.replace(",", "")))
    return [
        Product(id=product_id, name=name, price_lkr=price)
        for product_id, (name, price) in sorted(found.items())
    ]


def make_customers() -> list[Customer]:
    """Invent customers. The addresses and numbers belong to nobody."""
    return [
        Customer(
            id=number,
            name=name,
            email=f"{name.lower().replace(' ', '.')}@example.com",
            phone=f"070 000 {number:04}",
            city=city,
        )
        for number, (name, city) in enumerate(PEOPLE, start=1)
    ]


def pick_status(age: int, chance: random.Random) -> str:
    """Choose a status that fits the age of an order in days."""
    if age == 0:
        return chance.choice(["Placed", "Payment Pending", "Confirmed"])
    if age == 1:
        return chance.choice(["Confirmed", "Processing", "Packed"])
    if age <= 4:
        return chance.choice(["Dispatched", "In Transit", "Out for Delivery"])
    if age <= 7:
        return chance.choice(["Delivered", "Delivery Failed", "Returned to Hub"])
    return chance.choices(["Delivered", "Cancelled"], weights=[9, 1])[0]


def make_orders(customers: list[Customer], products: list[Product]) -> list[Order]:
    """Invent orders, oldest first. The same input always gives the same orders."""
    chance = random.Random(7)
    ages = sorted(chance.randint(0, 120) for _ in range(ORDER_COUNT - 10))
    ages = sorted(ages + list(range(10)), reverse=True)  # some orders are always new
    orders = []
    for number, age in enumerate(ages, start=101):
        placed_on = SEED_DAY - timedelta(days=age)
        status = pick_status(age, chance)
        has_left = status in (
            "Dispatched",
            "In Transit",
            "Out for Delivery",
            "Delivered",
            "Delivery Failed",
            "Returned to Hub",
        )
        delivered_on = placed_on + timedelta(days=chance.randint(2, 5))
        orders.append(
            Order(
                id=f"SS-ORD-{placed_on.year}-{number:06}",
                customer_id=chance.choice(customers).id,
                status=status,
                placed_on=placed_on,
                delivered_on=delivered_on if status == "Delivered" else None,
                tracking_number=f"SSX{number:09}" if has_left else None,
                items=[
                    OrderItem(
                        product_id=product.id,
                        quantity=chance.choice([1, 1, 1, 2]),
                        unit_price_lkr=product.price_lkr,
                    )
                    for product in chance.sample(products, k=chance.randint(1, 3))
                ],
            )
        )
    return orders


# Both rules come from the Payment Guide (SS-FIN-PAY-001). The days are rounded.
CASH_LIMIT_LKR = 50_000
REFUND_DAYS = {
    "Card": 14,
    "Bank transfer": 6,
    "ShopSphere Wallet": 1,
    "Cash on delivery": 9,
}


def make_payments(orders: list[Order]) -> list[Payment]:
    """Invent one payment for every order."""
    chance = random.Random(8)  # its own dice, so the orders stay the same
    payments = []
    for number, order in enumerate(orders, start=1):
        total = sum(item.quantity * item.unit_price_lkr for item in order.items)
        method = chance.choice(PAYMENT_METHODS)
        if method == "Cash on delivery" and total > CASH_LIMIT_LKR:
            method = "Card"
        paid_on = order.placed_on
        if order.status == "Payment Pending":
            method, paid_on = "Bank transfer", None
        elif method == "Cash on delivery":
            paid_on = order.delivered_on  # None until the courier has the money
        payments.append(
            Payment(
                id=number,
                order_id=order.id,
                method=method,
                amount_lkr=total,
                status="Paid" if paid_on else "Pending",
                paid_on=paid_on,
            )
        )
    return payments


def make_refunds(orders: list[Order], payments: list[Payment]) -> list[Refund]:
    """Refund paid orders that were cancelled, and one item of some others."""
    chance = random.Random(9)
    refunds = []
    for order, payment in zip(orders, payments, strict=True):
        if payment.status != "Paid":
            continue
        if order.status == "Cancelled":
            amount, initiated_on = payment.amount_lkr, order.placed_on
        elif order.delivered_on and chance.random() < 0.25:
            amount = order.items[0].unit_price_lkr
            initiated_on = order.delivered_on + timedelta(days=10)
        else:
            continue
        if initiated_on > SEED_DAY:
            continue
        completed_on = initiated_on + timedelta(days=REFUND_DAYS[payment.method])
        done = completed_on <= SEED_DAY
        refunds.append(
            Refund(
                id=len(refunds) + 1,
                order_id=order.id,
                amount_lkr=amount,
                status="Completed" if done else "Initiated",
                initiated_on=initiated_on,
                completed_on=completed_on if done else None,
            )
        )
    return refunds
