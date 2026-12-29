"""Connect to PostgreSQL, as the owner or as the read-only user."""

from pydantic import SecretStr
from sqlalchemy import URL, Engine, create_engine

from commerceiq.config.settings import Settings


def connect(settings: Settings) -> Engine:
    """Connect as the owner, who may change everything. Only for setup scripts."""
    if not settings.postgres_password.get_secret_value():
        raise ValueError("POSTGRES_PASSWORD is empty. Add it to the .env file.")
    return _engine(settings, settings.postgres_user, settings.postgres_password)


def connect_as_reader(settings: Settings) -> Engine:
    """Connect as the user who may only read. The assistant uses this one."""
    if not settings.postgres_reader_password.get_secret_value():
        raise ValueError("POSTGRES_READER_PASSWORD is empty. Add it to the .env file.")
    return _engine(
        settings, settings.postgres_reader_user, settings.postgres_reader_password
    )


def _engine(settings: Settings, user: str, password: SecretStr) -> Engine:
    url = URL.create(
        "postgresql+psycopg",
        username=user,
        password=password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    return create_engine(url, connect_args={"connect_timeout": 5})
