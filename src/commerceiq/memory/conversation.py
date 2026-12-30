"""Keep the last part of a conversation in Redis, for a short time only."""

import json
import logging
import secrets
import time
from typing import NamedTuple

from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from commerceiq.observability.tracing import hide_private
from commerceiq.security.gate import clean_question

logger = logging.getLogger(__name__)

MAX_TURNS = 4
MAX_ANSWER = 600  # characters: enough to know what "it" is
FORGET_AFTER = 30 * 60  # seconds without a new question


class Turn(NamedTuple):
    question: str
    answer: str


def connect_to_redis(url: str) -> Redis:
    """Connect without long waits: the customer should not wait for the memory."""
    return Redis.from_url(
        url,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
        retry=Retry(NoBackoff(), 0),
    )


def new_session_id() -> str:
    """Return an ID that nobody can guess."""
    return secrets.token_urlsafe(16)


class Conversation:
    """One conversation of one customer. Without Redis, the bot only forgets."""

    def __init__(self, redis: Redis, customer_id: int, session_id: str) -> None:
        self._redis = redis
        self._customer_id = customer_id
        # The customer is part of the key, so a stolen session ID opens nothing.
        self._key = f"chat:{customer_id}:{session_id}"

    def turns(self) -> list[Turn]:
        """Return the last turns, the oldest first."""
        try:
            return [
                Turn(*json.loads(turn)) for turn in self._redis.lrange(self._key, 0, -1)
            ]
        except RedisError as error:
            logger.warning("No memory: %s", type(error).__name__)
            return []

    def add(self, question: str, answer: str) -> None:
        """Save one turn, and drop the oldest one if there are too many."""
        turn = [hide_private(clean_question(text)) for text in (question, answer)]
        turn[1] = turn[1][:MAX_ANSWER]
        try:
            with self._redis.pipeline() as steps:  # all together, or nothing
                steps.rpush(self._key, json.dumps(turn))
                steps.ltrim(self._key, -MAX_TURNS, -1)
                steps.expire(self._key, FORGET_AFTER)
                steps.execute()
        except RedisError as error:
            logger.warning("Not remembered: %s", type(error).__name__)

    def count_question(self) -> int:
        """Return how many questions this customer asked in this minute."""
        key = f"speed:{self._customer_id}:{int(time.time() // 60)}"
        try:
            with self._redis.pipeline() as steps:
                steps.incr(key)
                steps.expire(key, 60)
                return steps.execute()[0]
        except RedisError as error:
            logger.warning("Speed is not checked: %s", type(error).__name__)
            return 0
