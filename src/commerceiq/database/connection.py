"""Connect to PostgreSQL, as the owner or as the read-only user."""

from pydantic import SecretStr
from sqlalchemy import URL, Engine, NullPool, create_engine

from commerceiq.config.settings import Settings


def connect(settings: Settings) -> Engine:
    """Connect as the owner, who may change everything. Only for setup scripts."""
    if not settings.postgres_password.get_secret_value():
        raise ValueError("POSTGRES_PASSWORD is empty. Add it to the .env file.")
    return _engine(settings, settings.postgres_user, settings.postgres_password)


def connect_as_reader(settings: Settings, customer_id: int) -> Engine:
    """Connect as the assistant. PostgreSQL shows only this customer's rows."""
    if not settings.postgres_reader_password.get_secret_value():
        raise ValueError("POSTGRES_READER_PASSWORD is empty. Add it to the .env file.")
    return _engine(
        settings,
        settings.postgres_reader_user,
        settings.postgres_reader_password,
        options=f"-c app.customer_id={int(customer_id)}",
    )


def connect_for_login(settings: Settings) -> Engine:
    """Connect as the user that may only look up accounts."""
    if not settings.postgres_login_password.get_secret_value():
        raise ValueError("POSTGRES_LOGIN_PASSWORD is empty. Add it to the .env file.")
    return _engine(
        settings, settings.postgres_login_user, settings.postgres_login_password
    )


def _engine(
    settings: Settings, user: str, password: SecretStr, options: str = ""
) -> Engine:
    url = URL.create(
        "postgresql+psycopg",
        username=user,
        password=password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    # NullPool closes each connection after use, so customers never share one.
    return create_engine(
        url,
        poolclass=NullPool,
        connect_args={"connect_timeout": 5, "options": options},
    )
