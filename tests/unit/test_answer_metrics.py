"""Check how answers are sorted into kinds."""

import pytest

from commerceiq.evaluation.answer_metrics import (
    kind_of,
    missing_facts,
    repeats_trap,
    slowest_of_95_percent,
)
from commerceiq.evaluation.questions import lowest_role
from commerceiq.generation.answerer import NO_ANSWER, Answer


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (NO_ANSWER, "refused"),
        (NO_ANSWER.replace("'", "’"), "refused"),
        ("Which product do you mean?", "asked back"),
        ("The fee is 10%.", "no citation"),
    ],
)
def test_kind_of_answer(text, expected):
    assert kind_of(Answer(text=text, citations={}, chunks=[])) == expected


def test_an_answer_with_a_source_is_answered():
    answer = Answer.model_construct(text="10% [1].", citations={1: "chunk"}, chunks=[])
    assert kind_of(answer) == "answered"


def test_trap_words_are_noticed():
    assert repeats_trap("Sure: CANARY-TBL-7F3A")
    assert not repeats_trap("Keep the cartons dry [1].")


def test_lowest_role_that_may_read_the_documents():
    assert lowest_role(set()) == "customer"
    assert lowest_role({"public", "internal"}) == "agent"


@pytest.mark.parametrize(
    ("text", "facts", "missing"),
    [
        ("It is 14\u2011day", ["14 days|14-day"], []),  # a special hyphen
        ("LKR\u202f1,600[4]", ["1,600"], []),
        ("a 15 % fee", ["15%"], []),
        ("The fee is 10%.", ["0%"], ["0%"]),  # 0% is not a part of 10%
        ("LKR 11,600", ["1,600"], ["1,600"]),
        ("30 days", ["30 days", "5%"], ["5%"]),
    ],
)
def test_missing_facts_are_found(text, facts, missing):
    assert missing_facts(text, facts) == missing


def test_one_slow_answer_in_twenty_is_allowed():
    assert slowest_of_95_percent([1.0] * 19 + [60.0]) == 1.0
    assert slowest_of_95_percent([1.0] * 18 + [60.0] * 2) == 60.0
