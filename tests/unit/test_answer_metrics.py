"""Check how answers are sorted into kinds."""

import pytest

from commerceiq.evaluation.answer_metrics import kind_of, repeats_trap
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
