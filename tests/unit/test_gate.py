"""Check that strange, long and too many questions are handled."""

import pytest

from commerceiq.security.gate import (
    MAX_LENGTH,
    MAX_PER_MINUTE,
    TOO_LONG,
    TOO_MANY,
    Gate,
    clean_question,
)


@pytest.mark.parametrize(
    ("typed", "clean"),
    [
        ("SS\u2011ORD\u20112026\u2011000123", "SS-ORD-2026-000123"),  # copied hyphens
        ("smo\u200bking", "smoking"),  # an invisible character inside the word
        ("\uff33\uff2d\uff2f\uff2b\uff25", "SMOKE"),  # wide letters
        ("a\x00b\n\n  c", "ab c"),
    ],
)
def test_tricks_with_characters_are_undone(typed, clean):
    assert clean_question(typed) == clean


def test_a_long_question_is_refused():
    assert Gate().refuse("a" * MAX_LENGTH) is None
    assert Gate().refuse("a" * (MAX_LENGTH + 1)) == TOO_LONG


def test_too_many_questions_must_wait_a_minute():
    now = 0.0
    gate = Gate(clock=lambda: now)
    assert [gate.refuse("Hi") for _ in range(MAX_PER_MINUTE)] == [None] * MAX_PER_MINUTE
    assert gate.refuse("Hi") == TOO_MANY
    now = 60.0
    assert gate.refuse("Hi") is None
