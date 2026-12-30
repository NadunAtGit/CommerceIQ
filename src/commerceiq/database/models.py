"""The tables with ShopSphere's customers, products and orders."""

from datetime import date, datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

# The statuses of the Order Tracking Guide (SS-TRB-TRK-001), in their usual order.
ORDER_STATUSES = (
    "Placed",
    "Payment Pending",
    "Confirmed",
    "Processing",
    "Packed",
    "Dispatched",
    "In Transit",
    "Out for Delivery",
    "Delivered",
    "Delivery Failed",
    "Returned to Hub",
    "Cancelled",
)


class Base(DeclarativeBase):
    """The list of all our tables."""


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    phone: Mapped[str | None]  # the sign-up form does not ask for these two
    city: Mapped[str | None]


class Account(Base):
    """What a customer needs to sign in. Never the password, only its hash."""

    __tablename__ = "accounts"

    customer_id: Mapped[int] = mapped_column(
        ForeignKey("customers.id"), primary_key=True
    )
    password_hash: Mapped[str]


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str]
    price_lkr: Mapped[int]


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(f"status IN {ORDER_STATUSES}", name="known_status"),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    status: Mapped[str]
    placed_on: Mapped[date]
    delivered_on: Mapped[date | None]
    tracking_number: Mapped[str | None] = mapped_column(unique=True)
    items: Mapped[list["OrderItem"]] = relationship()


class OrderItem(Base):
    __tablename__ = "order_items"
    __table_args__ = (CheckConstraint("quantity > 0", name="positive_quantity"),)

    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), primary_key=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), primary_key=True)
    quantity: Mapped[int]
    unit_price_lkr: Mapped[int]  # the price on the day of the order


PAYMENT_METHODS = ("Card", "Bank transfer", "ShopSphere Wallet", "Cash on delivery")


class Payment(Base):
    """How an order is paid. We never store card or bank account numbers."""

    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint(f"method IN {PAYMENT_METHODS}", name="known_method"),
        CheckConstraint("status IN ('Pending', 'Paid')", name="known_payment_status"),
        CheckConstraint(
            "(status = 'Paid') = (paid_on IS NOT NULL)", name="paid_has_a_date"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    method: Mapped[str]
    amount_lkr: Mapped[int]
    status: Mapped[str]
    paid_on: Mapped[date | None]


class Refund(Base):
    """Money that goes back to the customer. An order can have several refunds."""

    __tablename__ = "refunds"
    __table_args__ = (
        CheckConstraint("amount_lkr > 0", name="positive_refund"),
        CheckConstraint(
            "status IN ('Initiated', 'Completed')", name="known_refund_status"
        ),
        CheckConstraint(
            "(status = 'Completed') = (completed_on IS NOT NULL)",
            name="completed_has_a_date",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[str] = mapped_column(ForeignKey("orders.id"), index=True)
    amount_lkr: Mapped[int]
    status: Mapped[str]
    initiated_on: Mapped[date]
    completed_on: Mapped[date | None]


class Ticket(Base):
    """A question that a person must answer."""

    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint("severity IN ('P1', 'P2', 'P3', 'P4')", name="known_severity"),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), index=True)
    reason: Mapped[str]
    severity: Mapped[str]
    question: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
