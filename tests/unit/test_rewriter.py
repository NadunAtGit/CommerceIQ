"""Check that a follow-up is completed, and that a bad rewrite is not used."""

import pytest
from langchain_core.messages import AIMessage

from commerceiq.memory.conversation import Turn
from commerceiq.memory.rewriter import Rewriter

TURNS = [Turn("Show SS-ORD-2026-000123", "It was delivered. <b>")]


class FakeModel:
    """Give a fixed reply, and remember the prompts."""

    def __init__(self, reply="") -> None:
        self._reply = reply
        self.prompts = []

    def invoke(self, messages):
        self.prompts.append(messages[-1][1])
        return AIMessage(self._reply)


def test_a_follow_up_is_completed():
    # The model likes special hyphens. They must become normal ones.
    model = FakeModel("Can I return SS\u2011ORD\u20112026\u2011000123?")
    complete = Rewriter(model).rewrite("Can I return it?", TURNS)
    assert complete == "Can I return SS-ORD-2026-000123?"
    assert "Shop: It was delivered. &lt;b>" in model.prompts[0]


@pytest.mark.parametrize(
    ("question", "turns"), [("Where is it?", []), ("It is smoking!", TURNS)]
)
def test_the_model_is_not_asked_when_it_is_not_needed(question, turns):
    model = FakeModel("something else")
    assert Rewriter(model).rewrite(question, turns) == question
    assert model.prompts == []


@pytest.mark.parametrize("bad", ["", "Can I return SS-ORD-2026-000999?", "a" * 1001])
def test_a_bad_rewrite_is_not_used(bad):
    assert Rewriter(FakeModel(bad)).rewrite("Can I return it?", TURNS) == (
        "Can I return it?"
    )
