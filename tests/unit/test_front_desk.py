"""Check that each question reaches the right assistant, and only that one."""

from types import SimpleNamespace

import pytest
from langchain_core.exceptions import OutputParserException

from commerceiq.generation.answerer import AnswerError
from commerceiq.generation.combined_answerer import NO_ORDER
from commerceiq.orchestration.front_desk import FrontDesk
from commerceiq.orchestration.router import Route, Router


class FakeAssistant:
    """Remember every question and every search."""

    def __init__(self, answer) -> None:
        self._answer = answer
        self.asked = []
        self.searched = []

    def answer(self, question, **options):
        self.asked.append((question, options))
        return self._answer

    def find_chunks(self, question, role, include_expired):
        self.searched.append((question, role, include_expired))
        return []


@pytest.fixture
def documents():
    return FakeAssistant(SimpleNamespace(text="30 days [1].", citations={1: "chunk"}))


@pytest.fixture
def orders():
    return FakeAssistant("It was delivered.")


def make_desk(destination, documents, orders) -> FrontDesk:
    router = SimpleNamespace(choose=lambda question: destination)
    return FrontDesk(router, documents, orders, lambda question: [], model=None)


def test_a_rule_question_goes_to_the_documents(documents, orders):
    result = make_desk("documents", documents, orders).answer("How many days?")
    assert result["text"] == "30 days [1]."
    assert result["citations"] == {1: "chunk"}
    assert documents.asked == [("How many days?", {"role": "customer"})]
    assert orders.asked == []


def test_an_order_question_goes_to_the_orders(documents, orders):
    result = make_desk("orders", documents, orders).answer("Where is it?")
    assert result["text"] == "It was delivered."
    assert "citations" not in result
    assert documents.asked == []


def test_a_combined_question_searches_the_rules_and_the_orders(documents, orders):
    desk = make_desk("both", documents, orders)
    result = desk.answer("Can I return SS-ORD-2026-000123?")
    assert documents.searched == [("Can I return my order?", "customer", False)]
    assert result["text"] == NO_ORDER  # the fake order finder found nothing
    assert documents.asked == orders.asked == []


class FakeModel:
    """Act like a model that fills in the Route form, or fails to."""

    def __init__(self, reply) -> None:
        self._reply = reply

    def with_structured_output(self, schema, **options):
        return self

    def invoke(self, messages):
        if isinstance(self._reply, Exception):
            raise self._reply
        return self._reply


def test_the_router_returns_the_chosen_destination():
    assert Router(FakeModel(Route(destination="both"))).choose("Late?") == "both"


def test_an_unreadable_route_is_a_clear_error():
    with pytest.raises(AnswerError, match="router"):
        Router(FakeModel(OutputParserException("not JSON"))).choose("Late?")
