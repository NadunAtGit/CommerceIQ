"""Check an email address and a password, and create new accounts."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from psycopg import sql
from sqlalchemy import Connection, Engine, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from commerceiq.database.models import Account, Customer
from commerceiq.database.reader import create_user

_hasher = PasswordHasher()  # Argon2id, slow on purpose


def hash_password(password: str) -> str:
    """Return a text that proves the password, but does not reveal it."""
    return _hasher.hash(password)


# For unknown emails, so that they take as long as known ones.
NOBODY = hash_password("no account has this password")


def create_login_user(connection: Connection, user: str, password: str) -> None:
    """Create the user of the login. It can read and add accounts, never change them."""
    create_user(connection, user, password)
    name = sql.Identifier(user)
    with connection.connection.cursor() as cursor:
        cursor.execute(sql.SQL("GRANT SELECT ON accounts TO {}").format(name))
        cursor.execute(
            sql.SQL("GRANT SELECT (id, email) ON customers TO {}").format(name)
        )
        cursor.execute(sql.SQL("GRANT INSERT ON accounts TO {}").format(name))
        cursor.execute(
            sql.SQL("GRANT INSERT (name, email) ON customers TO {}").format(name)
        )
        # PostgreSQL takes the next customer number from this counter.
        cursor.execute(
            sql.SQL("GRANT USAGE ON SEQUENCE customers_id_seq TO {}").format(name)
        )


def _same_form(email: str) -> str:
    """Amaya@Example.com and amaya@example.com are the same person."""
    return email.strip().lower()


def sign_up(
    engine: Engine | Connection, name: str, email: str, password: str
) -> int | None:
    """Create a new customer and return the ID, or None if the email is taken.

    An account never joins an existing customer: we did not check the email, so
    somebody could sign up with another person's address and read their orders.
    """
    password_hash = hash_password(password)
    new_customer = (
        insert(Customer)
        .values(name=name.strip(), email=_same_form(email))
        .on_conflict_do_nothing(index_elements=[Customer.email])
        .returning(Customer.id)
    )
    with Session(engine) as session:
        customer_id = session.scalar(new_customer)
        if customer_id is not None:
            session.execute(
                insert(Account).values(
                    customer_id=customer_id, password_hash=password_hash
                )
            )
        session.commit()  # both rows, or none
    return customer_id


def check_login(engine: Engine | Connection, email: str, password: str) -> int | None:
    """Return the customer's ID, or None if the email or password is wrong."""
    query = (
        select(Account.customer_id, Account.password_hash)
        .join(Customer, Customer.id == Account.customer_id)
        .where(Customer.email == _same_form(email))
    )
    with Session(engine) as session:
        account = session.execute(query).first()
    try:
        _hasher.verify(account.password_hash if account else NOBODY, password)
    except VerifyMismatchError:
        return None
    return account.customer_id if account else None
