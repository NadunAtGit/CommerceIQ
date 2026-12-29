"""Look up orders with fixed queries. Every query needs the customer's ID."""

from datetime import date

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from commerceiq.database.models import Order, OrderItem, Payment, Product, Refund


class Summary(BaseModel):
    """Read only the fields below from a table row, and ignore the rest."""

    model_config = ConfigDict(from_attributes=True)


class ItemSummary(Summary):
    name: str
    quantity: int
    unit_price_lkr: int


class PaymentSummary(Summary):
    method: str
    amount_lkr: int
    status: str
    paid_on: date | None


class RefundSummary(Summary):
    amount_lkr: int
    status: str
    initiated_on: date
    completed_on: date | None


class OrderSummary(BaseModel):
    """What a customer may see about their own order."""

    order_id: str
    status: str
    placed_on: date
    delivered_on: date | None
    tracking_number: str | None
    items: list[ItemSummary]
    payments: list[PaymentSummary]
    refunds: list[RefundSummary]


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
    """Add the items, payments and refunds. Only call this for a checked order."""
    items = session.execute(
        select(Product.name, OrderItem.quantity, OrderItem.unit_price_lkr)
        .join(Product, Product.id == OrderItem.product_id)
        .where(OrderItem.order_id == order.id)
        .order_by(Product.name)
    )
    payments = session.scalars(
        select(Payment).where(Payment.order_id == order.id).order_by(Payment.id)
    )
    refunds = session.scalars(
        select(Refund).where(Refund.order_id == order.id).order_by(Refund.id)
    )
    return OrderSummary(
        order_id=order.id,
        status=order.status,
        placed_on=order.placed_on,
        delivered_on=order.delivered_on,
        tracking_number=order.tracking_number,
        items=[ItemSummary.model_validate(row) for row in items],
        payments=[PaymentSummary.model_validate(row) for row in payments],
        refunds=[RefundSummary.model_validate(row) for row in refunds],
    )
