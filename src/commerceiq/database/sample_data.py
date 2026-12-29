"""Invent customers and orders. The products come from the real catalogues."""

import random
import re
from datetime import date, timedelta

from commerceiq.database.models import Customer, Order, OrderItem, Product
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
