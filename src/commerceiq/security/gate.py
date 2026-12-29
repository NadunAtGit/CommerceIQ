"""Check a question before any model, search or database sees it."""

import time
import unicodedata
from collections import deque
from collections.abc import Callable

MAX_LENGTH = 1000
MAX_PER_MINUTE = 10
HOTLINE = "+94 11 000 4567"
TOO_LONG = f"Please ask a shorter question, with at most {MAX_LENGTH} characters."
TOO_MANY = (
    f"Please wait a minute before you ask again. If it is urgent, call {HOTLINE}."
)

HYPHENS = str.maketrans("\u2010\u2011\u2012\u2013\u2212", "-----")


def clean_question(text: str) -> str:
    """Use normal letters and hyphens, and remove invisible characters."""
    text = unicodedata.normalize("NFKC", text).translate(HYPHENS)
    visible = (
        " " if char.isspace() else char
        for char in text
        if char.isspace() or unicodedata.category(char)[0] != "C"
    )
    return " ".join("".join(visible).split())


class Gate:
    """Refuse questions that are too long, or that come too fast."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._times: deque[float] = deque()

    def refuse(self, question: str) -> str | None:
        """Return the reason for a refusal, or None if the question may pass."""
        if len(question) > MAX_LENGTH:
            return TOO_LONG
        now = self._clock()
        while self._times and now - self._times[0] >= 60:
            self._times.popleft()
        if len(self._times) >= MAX_PER_MINUTE:
            return TOO_MANY
        self._times.append(now)
        return None
