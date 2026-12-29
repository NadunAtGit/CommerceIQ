"""Look up orders with fixed queries. Every query needs the customer's ID."""

from datetime import date

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceiq.database.models import Order, OrderItem, Product


class ItemSummary(BaseModel):
    name: str
    quantity: int
    unit_price_lkr: int


class OrderSummary(BaseModel):
    """What a customer may see about their own order."""

    order_id: str
    status: str
    placed_on: date
    delivered_on: date | None
    tracking_number: str | None
    items: list[ItemSummary]


def find_order(
    session: Session, customer_id: int, order_id: str
) -> OrderSummary | None:
    """Return this customer's order, or None.

    None means "no such order" or "not your order". The caller cannot tell which,
    so nobody can find out which order numbers exist.
    """
    order = session.scalar(
        select(Order).where(
            Order.id == order_id.strip().upper(),
            Order.customer_id == customer_id,
        )
    )
    return _summarise(session, order) if order else None


def recent_orders(
    session: Session, customer_id: int, limit: int = 5
) -> list[OrderSummary]:
    """Return this customer's newest orders first."""
    orders = session.scalars(
        select(Order)
        .where(Order.customer_id == customer_id)
        .order_by(Order.placed_on.desc(), Order.id.desc())
        .limit(limit)
    )
    return [_summarise(session, order) for order in orders.all()]


def _summarise(session: Session, order: Order) -> OrderSummary:
    rows = session.execute(
        select(Product.name, OrderItem.quantity, OrderItem.unit_price_lkr)
        .join(Product, Product.id == OrderItem.product_id)
        .where(OrderItem.order_id == order.id)
        .order_by(Product.name)
    )
    return OrderSummary(
        order_id=order.id,
        status=order.status,
        placed_on=order.placed_on,
        delivered_on=order.delivered_on,
        tracking_number=order.tracking_number,
        items=[ItemSummary(**row._mapping) for row in rows],
    )
