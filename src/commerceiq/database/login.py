"""Check an email address and a password."""

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from psycopg import sql
from sqlalchemy import Connection, Engine, select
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
    """Create the user of the login. It can read accounts, and nothing else."""
    create_user(connection, user, password)
    name = sql.Identifier(user)
    with connection.connection.cursor() as cursor:
        cursor.execute(sql.SQL("GRANT SELECT ON accounts TO {}").format(name))
        cursor.execute(
            sql.SQL("GRANT SELECT (id, email) ON customers TO {}").format(name)
        )


def check_login(engine: Engine | Connection, email: str, password: str) -> int | None:
    """Return the customer's ID, or None if the email or password is wrong."""
    query = (
        select(Account.customer_id, Account.password_hash)
        .join(Customer, Customer.id == Account.customer_id)
        .where(Customer.email == email.strip().lower())
    )
    with Session(engine) as session:
        account = session.execute(query).first()
    try:
        _hasher.verify(account.password_hash if account else NOBODY, password)
    except VerifyMismatchError:
        return None
    return account.customer_id if account else None
