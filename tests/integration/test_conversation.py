"""Check the memory on a real Redis."""

import pytest
from redis import RedisError

from commerceiq.config.settings import Settings
from commerceiq.memory.conversation import (
    FORGET_AFTER,
    MAX_TURNS,
    Conversation,
    connect_to_redis,
    new_session_id,
)

CUSTOMER = -1  # no real customer has this number


@pytest.fixture
def redis():
    redis = connect_to_redis(Settings().redis_url)
    try:
        redis.ping()
    except RedisError:
        pytest.skip("Cannot use Redis. Is Docker on?")
    yield redis
    for key in redis.scan_iter(f"*:{CUSTOMER}:*"):  # only what the tests made
        redis.delete(key)


def test_only_the_last_turns_are_remembered(redis):
    conversation = Conversation(redis, CUSTOMER, "a")
    for number in range(MAX_TURNS + 2):
        conversation.add(f"Q{number}", f"A{number}")
    assert conversation.turns()[0] == ("Q2", "A2")
    assert len(conversation.turns()) == MAX_TURNS
    assert 0 < redis.ttl(f"chat:{CUSTOMER}:a") <= FORGET_AFTER


def test_private_details_are_not_saved(redis):
    conversation = Conversation(redis, CUSTOMER, "a")
    conversation.add("Call 0771234567", "Mail sent to me@example.com. " + "x" * 1000)
    turn = conversation.turns()[0]
    assert turn.question == "Call <phone>"
    assert turn.answer.startswith("Mail sent to <email>")
    assert len(turn.answer) == 600


def test_another_customer_or_session_sees_nothing(redis):
    Conversation(redis, CUSTOMER, "a").add("Q", "A")
    assert Conversation(redis, CUSTOMER - 1, "a").turns() == []
    assert Conversation(redis, CUSTOMER, "b").turns() == []


def test_the_speed_is_counted_for_the_customer_not_the_session(redis, monkeypatch):
    monkeypatch.setattr("commerceiq.memory.conversation.time.time", lambda: 600.0)
    first, second = (Conversation(redis, CUSTOMER, name) for name in "ab")
    assert [first.count_question(), second.count_question()] == [1, 2]
    monkeypatch.setattr("commerceiq.memory.conversation.time.time", lambda: 660.0)
    assert first.count_question() == 1


def test_without_redis_the_bot_only_forgets():
    nothing = connect_to_redis("redis://127.0.0.1:1/0")  # nobody listens here
    conversation = Conversation(nothing, CUSTOMER, new_session_id())
    conversation.add("Q", "A")
    assert conversation.turns() == []
    assert conversation.count_question() == 0
