"""Check the notes, the search question and the combined answer."""

from datetime import date

import pytest
from langchain_core.messages import AIMessage

from commerceiq.database.orders import OrderSummary
from commerceiq.generation.answerer import AnswerError
from commerceiq.generation.combined_answerer import (
    NO_ORDER,
    describe_order,
    rule_question,
    write_combined_answer,
)

TODAY = date(2026, 12, 30)
ORDER = OrderSummary(
    order_id="SS-ORD-2026-000123",
    status="Delivered",
    placed_on=date(2026, 11, 6),
    delivered_on=date(2026, 11, 9),
    tracking_number=None,
    items=[],
    payments=[],
    refunds=[],
)


class FakeModel:
    """Give one fixed reply, and remember the prompt."""

    prompt = None

    def __init__(self, reply: str) -> None:
        self._reply = reply

    def invoke(self, messages):
        self.prompt = messages[-1][1]
        return AIMessage(self._reply)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Can I return my order SS-ORD-2026-000123?", "Can I return my order?"),
        ("Can I cancel ss-ord-2026-000160 now?", "Can I cancel my order now?"),
        ("Is my laptop under warranty?", "Is my laptop under warranty?"),
    ],
)
def test_the_search_never_sees_an_order_number(question, expected):
    assert rule_question(question) == expected


def test_the_days_are_counted_by_our_code():
    note = describe_order(ORDER, TODAY)
    assert '"days_since_order": 54' in note
    assert '"days_since_delivery": 51' in note
    on_its_way = ORDER.model_copy(update={"delivered_on": None})
    assert "days_since_delivery" not in describe_order(on_its_way, TODAY)


def test_without_an_order_the_model_is_not_asked():
    model = FakeModel("The model must not be asked.")
    answer = write_combined_answer(model, "Can I return it?", [], [], TODAY)
    assert answer.text == NO_ORDER
    assert model.prompt is None


def test_the_model_gets_today_the_order_and_the_question():
    model = FakeModel("No, it is too late.")
    answer = write_combined_answer(model, "Can I return it?", [ORDER], [], TODAY)
    assert answer.text == "No, it is too late."
    assert "Today is 2026-12-30." in model.prompt
    assert ORDER.order_id in model.prompt
    assert model.prompt.endswith("Can I return it?")


@pytest.mark.parametrize("reply", ["", "30 days [3]"])
def test_empty_answers_and_invented_sources_are_errors(reply):
    with pytest.raises(AnswerError):
        write_combined_answer(FakeModel(reply), "Late?", [ORDER], [], TODAY)


def test_a_mark_for_the_notes_is_removed():
    model = FakeModel("It was delivered [note].")
    answer = write_combined_answer(model, "Late?", [ORDER], [], TODAY)
    assert answer.text == "It was delivered."
