"""Create the database user of the assistant, who may only read."""

from psycopg import sql
from sqlalchemy import Connection, text

# Not customers: the assistant never needs names, emails or phone numbers.
READABLE_TABLES = ("orders", "order_items", "products", "payments", "refunds")


def create_reader(connection: Connection, user: str, password: str) -> None:
    """Create the user if needed, set the password, and allow reading only."""
    find_user = text("SELECT 1 FROM pg_roles WHERE rolname = :user")
    verb = "ALTER" if connection.scalar(find_user, {"user": user}) else "CREATE"
    # These commands cannot take parameters, so psycopg quotes every part instead.
    # We skip SQLAlchemy here, because its error messages would show the password.
    with connection.connection.cursor() as cursor:
        cursor.execute(
            sql.SQL(verb + " ROLE {} LOGIN PASSWORD {}").format(
                sql.Identifier(user), sql.Literal(password)
            )
        )
        for table in READABLE_TABLES:
            cursor.execute(
                sql.SQL("GRANT SELECT ON {} TO {}").format(
                    sql.Identifier(table), sql.Identifier(user)
                )
            )
