"""Check that each question reaches the right assistant, and only that one."""

from datetime import date
from types import SimpleNamespace

import pytest
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage

from commerceiq.database.orders import OrderSummary
from commerceiq.generation.answerer import AnswerError
from commerceiq.generation.combined_answerer import NO_ORDER
from commerceiq.orchestration.front_desk import FrontDesk
from commerceiq.orchestration.router import Route, Router
from commerceiq.security.gate import TOO_LONG, TOO_MANY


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


def fake_ticket(reason, question) -> str:
    return f"T-{reason}"


class FakeConversation:
    """Remember in a list instead of in Redis."""

    def __init__(self) -> None:
        self.saved = []
        self.count = 1

    def turns(self):
        return self.saved

    def add(self, question, answer):
        self.saved.append((question, answer))

    def count_question(self):
        return self.count


class FakeRewriter:
    """Complete the question only when there is something to remember."""

    def rewrite(self, question, turns):
        return f"{question} (about {turns[-1][0]})" if turns else question


def make_desk(
    destination, documents, orders, found=(), model=None, conversation=None
) -> FrontDesk:
    return FrontDesk(
        router=SimpleNamespace(choose=lambda question: destination),
        documents=documents,
        orders=orders,
        order_finder=lambda question: list(found),
        model=model,
        write_ticket=fake_ticket,
        rewriter=FakeRewriter(),
        conversation=conversation or FakeConversation(),
    )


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


ORDER = OrderSummary(
    order_id="SS-ORD-2026-000134",
    status="Delivered",
    placed_on=date(2026, 12, 10),
    delivered_on=date(2026, 12, 12),
    tracking_number=None,
    items=[],
    payments=[],
    refunds=[],
)


class WritingModel:
    """Give one reply after the other, and remember the prompts."""

    def __init__(self, *replies: str) -> None:
        self._replies = iter(replies)
        self.prompts = []

    def invoke(self, messages):
        self.prompts.append(messages[-1][1])
        return AIMessage(next(self._replies))


def ask_with(model, documents, orders) -> str:
    desk = make_desk("both", documents, orders, [ORDER], model)
    return desk.answer("When do I get my money?")["text"]


def test_a_good_answer_needs_one_attempt(documents, orders):
    model = WritingModel("It was delivered on 12 December 2026.")
    assert "12 December" in ask_with(model, documents, orders)
    assert len(model.prompts) == 1


def test_an_invented_date_gets_a_second_attempt(documents, orders):
    model = WritingModel("On 12 January 2031.", "I don't know the date.")
    assert ask_with(model, documents, orders) == "I don't know the date."
    assert "not in the notes or passages: 12 January 2031" in model.prompts[1]


def test_after_two_bad_answers_a_person_takes_over(documents, orders):
    model = WritingModel("On 12 January 2031.", "On 13 January 2031.")
    assert "ticket T-no_answer" in ask_with(model, documents, orders)


def test_a_customer_who_wants_a_person_gets_one(documents, orders):
    result = make_desk("person", documents, orders).answer("Get me a human!")
    assert "ticket T-person" in result["text"]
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


@pytest.mark.parametrize(
    "question", ["My charger is SMOKING", "I got an electric shock", "It is swollen"]
)
def test_danger_is_found_without_the_model(question):
    broken = FakeModel(RuntimeError("Groq is down"))
    assert Router(broken).choose(question) == "danger"


def test_the_router_returns_the_chosen_destination():
    assert Router(FakeModel(Route(destination="both"))).choose("Late?") == "both"


def test_an_unreadable_route_is_a_clear_error():
    with pytest.raises(AnswerError, match="router"):
        Router(FakeModel(OutputParserException("not JSON"))).choose("Late?")


def test_a_blocked_question_reaches_nobody(documents, orders):
    result = make_desk("documents", documents, orders).answer("a" * 1001)
    assert (result["destination"], result["text"]) == ("blocked", TOO_LONG)
    assert documents.asked == []


def test_a_fast_customer_must_wait(documents, orders):
    conversation = FakeConversation()
    conversation.count = 11
    desk = make_desk("documents", documents, orders, conversation=conversation)
    assert desk.answer("Hi")["text"] == TOO_MANY
    assert conversation.saved == []


def test_a_follow_up_is_completed_and_remembered(documents, orders):
    conversation = FakeConversation()
    desk = make_desk("orders", documents, orders, conversation=conversation)
    desk.answer("My TV")
    desk.answer("Where is it?")
    assert orders.asked[1][0] == "Where is it? (about My TV)"
    assert conversation.saved[1] == ("Where is it? (about My TV)", "It was delivered.")
