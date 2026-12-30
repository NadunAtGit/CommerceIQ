"""Remember in Redis who is signed in."""

import hashlib
import json
from typing import NamedTuple

from redis import Redis

from commerceiq.memory.conversation import new_session_id

SIGNED_IN_FOR = 8 * 60 * 60  # seconds
MAX_ATTEMPTS = 5
ATTEMPTS_FOR = 15 * 60  # seconds
MAX_SIGN_UPS = 20  # in one hour, for the whole shop


class Visitor(NamedTuple):
    customer_id: int
    conversation_id: str


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


class Sessions:
    """Without Redis, nobody can sign in. Security must not fail open."""

    def __init__(self, redis: Redis) -> None:
        self._redis = redis

    def start(self, customer_id: int) -> str:
        """Return a secret token. We save only its hash, like with a password."""
        token = new_session_id()
        visitor = json.dumps([customer_id, new_session_id()])
        self._redis.set(f"login:{_hash(token)}", visitor, ex=SIGNED_IN_FOR)
        return token

    def find(self, token: str) -> Visitor | None:
        saved = self._redis.get(f"login:{_hash(token)}")
        return Visitor(*json.loads(saved)) if saved else None

    def end(self, token: str) -> None:
        self._redis.delete(f"login:{_hash(token)}")

    def may_try(self, email: str) -> bool:
        """Count the attempt, and say if this email has any left."""
        key = f"attempts:{_hash(email.strip().lower())}"
        return self._count(key, ATTEMPTS_FOR) <= MAX_ATTEMPTS

    def may_sign_up(self) -> bool:
        """Stop a script that creates accounts, because each one costs us Groq calls."""
        return self._count("sign-ups", 60 * 60) <= MAX_SIGN_UPS

    def _count(self, key: str, seconds: int) -> int:
        with self._redis.pipeline() as steps:
            steps.incr(key)
            steps.expire(key, seconds, nx=True)  # start the clock only once
            return steps.execute()[0]

    def forget_attempts(self, email: str) -> None:
        self._redis.delete(f"attempts:{_hash(email.strip().lower())}")
