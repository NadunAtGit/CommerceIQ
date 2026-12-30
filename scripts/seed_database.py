"""Create the tables and the read-only user, and fill in invented data."""

from pathlib import Path

from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect
from commerceiq.database.login import create_login_user, hash_password
from commerceiq.database.models import Account, Base
from commerceiq.database.reader import create_reader
from commerceiq.database.sample_data import (
    make_customers,
    make_orders,
    make_payments,
    make_refunds,
    read_products,
)
from commerceiq.ingestion.models import SearchChunk

CHUNKS_PATH = Path(__file__).resolve().parents[1] / "data/processed/chunks.jsonl"


def main() -> None:
    settings = Settings()
    reader_password = settings.postgres_reader_password.get_secret_value()
    if not reader_password:
        raise SystemExit("POSTGRES_READER_PASSWORD is empty. Add it to the .env file.")
    login_password = settings.postgres_login_password.get_secret_value()
    demo_password = settings.demo_password.get_secret_value()
    if not login_password or len(demo_password) < 12:
        raise SystemExit(
            "Set POSTGRES_LOGIN_PASSWORD, and a DEMO_PASSWORD of 12 letters or more."
        )
    if not CHUNKS_PATH.is_file():
        raise SystemExit("No chunks found. Run scripts/chunk.py first.")
    lines = CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
    products = read_products([SearchChunk.model_validate_json(line) for line in lines])
    customers = make_customers()
    orders = make_orders(customers, products)
    payments = make_payments(orders)
    refunds = make_refunds(orders, payments)
    print(f"{len(customers)} customers, {len(products)} products, {len(orders)} orders")
    print(f"{len(payments)} payments, {len(refunds)} refunds")

    engine = connect(settings)
    try:
        Base.metadata.drop_all(engine)  # start clean: all this data is invented
    except OperationalError as error:
        raise SystemExit(f"Cannot use PostgreSQL: {error.orig}") from error
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([*customers, *products])
        session.flush()  # orders point to these rows, so they must exist first
        # We chose these IDs ourselves, so tell PostgreSQL where to go on counting.
        session.execute(
            text("SELECT setval('customers_id_seq', (SELECT max(id) FROM customers))")
        )
        session.add_all(
            Account(customer_id=person.id, password_hash=hash_password(demo_password))
            for person in customers
        )
        session.add_all(orders)
        session.flush()
        session.add_all([*payments, *refunds])
        session.commit()
    with engine.begin() as connection:  # last, because new tables have no permissions
        create_reader(connection, settings.postgres_reader_user, reader_password)
        create_login_user(connection, settings.postgres_login_user, login_password)
    print("Saved in PostgreSQL, with the users for the assistant and the login.")


if __name__ == "__main__":
    main()
