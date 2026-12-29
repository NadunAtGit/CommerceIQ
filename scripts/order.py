"""Look up orders as one customer. The customer number stands in for a login."""

import argparse

from sqlalchemy.orm import Session

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect_as_reader
from commerceiq.database.orders import OrderSummary, find_order, recent_orders


def show(order: OrderSummary) -> None:
    print(f"{order.order_id}  {order.status}  placed {order.placed_on}")
    if order.delivered_on:
        print(f"  delivered {order.delivered_on}")
    if order.tracking_number:
        print(f"  tracking {order.tracking_number}")
    for item in order.items:
        print(f"  {item.quantity} x {item.name}, LKR {item.unit_price_lkr:,} each")
    for payment in order.payments:
        print(f"  {payment.status}: LKR {payment.amount_lkr:,} by {payment.method}")
    for refund in order.refunds:
        print(f"  refund of LKR {refund.amount_lkr:,}: {refund.status}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("order_id", nargs="?", help="leave out to list recent orders")
    parser.add_argument("--customer", type=int, required=True)
    parser.add_argument("--sql", action="store_true", help="print the SQL we send")
    args = parser.parse_args()

    engine = connect_as_reader(Settings(), args.customer)
    engine.echo = args.sql
    with Session(engine) as session:
        if args.order_id is None:
            orders = recent_orders(session, args.customer)
        else:
            order = find_order(session, args.customer, args.order_id)
            orders = [order] if order else []
    if not orders:
        print("No order found for this customer.")
    for order in orders:
        show(order)


if __name__ == "__main__":
    main()
