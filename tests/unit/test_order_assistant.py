"""Check the conversation between model and tools, using a scripted model."""

import pytest
from langchain_core.messages import AIMessage
from langchain_core.tools import tool

from commerceiq.generation.answerer import AnswerError
from commerceiq.generation.order_assistant import MAX_ROUNDS, OrderAssistant


@tool
def get_order(order_id: str) -> str:
    """Get one order."""
    return f"{order_id} is Delivered"


class ScriptedModel:
    """Give fixed replies, and remember the last messages it was sent."""

    def __init__(self, *replies: AIMessage) -> None:
        self._replies = iter(replies)

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.seen = list(messages)
        return next(self._replies)


def call(name: str = "get_order", **values) -> AIMessage:
    return AIMessage("", tool_calls=[{"name": name, "args": values, "id": "1"}])


def test_the_model_gets_the_result_of_its_tool():
    model = ScriptedModel(call(order_id="A1"), AIMessage("It was delivered."))
    assert OrderAssistant(model, [get_order]).answer("Where is A1?") == (
        "It was delivered."
    )
    assert model.seen[-1].content == "A1 is Delivered"


def test_the_model_may_answer_without_a_tool():
    model = ScriptedModel(AIMessage("I can only help with orders."))
    answer = OrderAssistant(model, [get_order]).answer("Tell me a joke")
    assert answer == "I can only help with orders."


@pytest.mark.parametrize(
    ("mistake", "message"),
    [
        (call("delete_order", order_id="A1"), "This tool does not exist."),
        (call(number="A1"), "The input was wrong."),
    ],
)
def test_the_model_hears_about_its_mistakes(mistake, message):
    model = ScriptedModel(mistake, AIMessage("Sorry."))
    assert OrderAssistant(model, [get_order]).answer("Where is A1?") == "Sorry."
    assert model.seen[-1].content == message


def test_a_model_that_never_stops_is_stopped():
    model = ScriptedModel(*[call(order_id="A1")] * (MAX_ROUNDS + 1))
    with pytest.raises(AnswerError, match="rounds"):
        OrderAssistant(model, [get_order]).answer("Where is A1?")


def test_an_empty_answer_is_an_error():
    with pytest.raises(AnswerError, match="empty"):
        OrderAssistant(ScriptedModel(AIMessage(" ")), [get_order]).answer("Hi")
