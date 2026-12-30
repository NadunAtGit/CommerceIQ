"""Check the login on a real PostgreSQL, and the sessions on a real Redis."""

import pytest
from redis import RedisError
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from commerceiq.api.sessions import MAX_ATTEMPTS, Sessions
from commerceiq.config.settings import Settings
from commerceiq.database.login import (
    check_login,
    create_login_user,
    hash_password,
    sign_up,
)
from commerceiq.database.models import Account
from commerceiq.memory.conversation import connect_to_redis, new_session_id


@pytest.fixture
def login_user(session):
    """Become the user of the login, which exists only inside this test."""
    session.add(Account(customer_id=1, password_hash=hash_password("right")))
    session.flush()
    # The fixture chose the IDs 1 and 2, so PostgreSQL must count on from 2.
    session.execute(text("SELECT setval('customers_id_seq', 2)"))
    create_login_user(session.connection(), "test_login", "secret")
    session.execute(text("GRANT USAGE ON SCHEMA test_only TO test_login"))
    session.execute(text("SET LOCAL ROLE test_login"))
    return session.connection()


@pytest.mark.parametrize(
    ("email", "password", "customer_id"),
    [
        ("a@example.com", "right", 1),
        (" A@Example.com ", "right", 1),
        ("a@example.com", "wrong", None),
        ("b@example.com", "right", None),  # a customer without an account
        ("nobody@example.com", "no account has this password", None),
    ],
)
def test_only_the_right_password_opens_the_account(
    login_user, email, password, customer_id
):
    assert check_login(login_user, email, password) == customer_id


@pytest.mark.parametrize("table", ["orders", "tickets", "customers"])
def test_the_login_user_cannot_read_anything_else(login_user, table):
    with pytest.raises(ProgrammingError, match="permission denied"):
        login_user.execute(text(f"SELECT * FROM {table}"))


def test_a_new_customer_can_sign_in(login_user):
    new_id = sign_up(login_user, " Nila ", "Nila@Example.com", "a long password")
    assert new_id not in (None, 1)
    assert check_login(login_user, "nila@example.com", "a long password") == new_id


def test_nobody_can_take_over_an_existing_customer(login_user):
    # A has an account and B has none, but both are customers with orders.
    assert sign_up(login_user, "Eve", "A@example.com", "evil password") is None
    assert sign_up(login_user, "Eve", "b@example.com", "evil password") is None
    assert check_login(login_user, "a@example.com", "right") == 1


@pytest.mark.parametrize(
    "command",
    [
        "UPDATE accounts SET password_hash = 'x'",
        "DELETE FROM accounts",
        "UPDATE customers SET email = 'x'",
    ],
)
def test_the_login_user_cannot_change_accounts(login_user, command):
    with pytest.raises(ProgrammingError, match="permission denied"):
        login_user.execute(text(command))


@pytest.fixture
def sessions():
    redis = connect_to_redis(Settings().redis_url)
    try:
        redis.ping()
    except RedisError:
        pytest.skip("Cannot use Redis. Is Docker on?")
    return Sessions(redis)


def test_a_session_ends_when_the_customer_signs_out(sessions):
    token = sessions.start(customer_id=1)
    assert sessions.find(token).customer_id == 1
    sessions.end(token)
    assert sessions.find(token) is None


def test_the_attempts_are_counted(sessions):
    email = f"{new_session_id()}@example.com"
    assert [sessions.may_try(email) for _ in range(MAX_ATTEMPTS)] == [True] * 5
    assert not sessions.may_try(email.upper())
    sessions.forget_attempts(email)
    assert sessions.may_try(email)
    sessions.forget_attempts(email)
