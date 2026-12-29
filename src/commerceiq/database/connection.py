"""Connect to PostgreSQL."""

from sqlalchemy import URL, Engine, create_engine

from commerceiq.config.settings import Settings


def connect(settings: Settings) -> Engine:
    """Return an engine, which opens connections when they are needed."""
    if not settings.postgres_password.get_secret_value():
        raise ValueError("POSTGRES_PASSWORD is empty. Add it to the .env file.")
    url = URL.create(
        "postgresql+psycopg",
        username=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    return create_engine(url, connect_args={"connect_timeout": 5})
