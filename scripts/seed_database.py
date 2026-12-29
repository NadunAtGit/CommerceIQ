"""Create the tables in PostgreSQL, and fill them with invented data."""

from pathlib import Path

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect
from commerceiq.database.models import Base
from commerceiq.database.sample_data import make_customers, make_orders, read_products
from commerceiq.ingestion.models import SearchChunk

CHUNKS_PATH = Path(__file__).resolve().parents[1] / "data/processed/chunks.jsonl"


def main() -> None:
    if not CHUNKS_PATH.is_file():
        raise SystemExit("No chunks found. Run scripts/chunk.py first.")
    lines = CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
    products = read_products([SearchChunk.model_validate_json(line) for line in lines])
    customers = make_customers()
    orders = make_orders(customers, products)
    print(f"{len(customers)} customers, {len(products)} products, {len(orders)} orders")

    engine = connect(Settings())
    try:
        Base.metadata.drop_all(engine)  # start clean: all this data is invented
    except OperationalError as error:
        raise SystemExit(f"Cannot use PostgreSQL: {error.orig}") from error
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([*customers, *products])
        session.flush()  # orders point to these rows, so they must exist first
        session.add_all(orders)
        session.commit()
    print("Saved in PostgreSQL.")


if __name__ == "__main__":
    main()
