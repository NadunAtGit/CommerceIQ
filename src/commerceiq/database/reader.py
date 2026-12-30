"""Create the database user of the assistant, with as few rights as possible."""

from psycopg import sql
from sqlalchemy import Connection, text

# Not customers: the assistant never needs names, emails or phone numbers.
READABLE_TABLES = ("orders", "order_items", "products", "payments", "refunds")
WRITABLE_TABLE = "tickets"  # like a letterbox: put in, but never read or change

# Which rows the user may touch. Without a customer, the answer is: none.
MY_ID = "NULLIF(current_setting('app.customer_id', true), '')::int"
MY_ORDER = "order_id IN (SELECT id FROM orders)"  # sees only my orders, see below
ROW_RULES = {
    "orders": f"FOR SELECT TO {{}} USING (customer_id = {MY_ID})",
    "order_items": f"FOR SELECT TO {{}} USING ({MY_ORDER})",
    "payments": f"FOR SELECT TO {{}} USING ({MY_ORDER})",
    "refunds": f"FOR SELECT TO {{}} USING ({MY_ORDER})",
    "tickets": f"FOR INSERT TO {{}} WITH CHECK (customer_id = {MY_ID})",
}


def create_user(connection: Connection, user: str, password: str) -> None:
    """Create a database user if needed, and set the password."""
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


def create_reader(connection: Connection, user: str, password: str) -> None:
    """Create the user of the assistant, and allow only what it needs."""
    create_user(connection, user, password)
    name = sql.Identifier(user)
    with connection.connection.cursor() as cursor:
        permissions = [("SELECT", table) for table in READABLE_TABLES]
        permissions.append(("INSERT", WRITABLE_TABLE))
        for permission, table in permissions:
            cursor.execute(
                sql.SQL("GRANT " + permission + " ON {} TO {}").format(
                    sql.Identifier(table), name
                )
            )
        for table, rule in ROW_RULES.items():
            cursor.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
            cursor.execute(f"DROP POLICY IF EXISTS own_rows ON {table}")
            cursor.execute(
                sql.SQL(f"CREATE POLICY own_rows ON {table} {rule}").format(name)
            )
