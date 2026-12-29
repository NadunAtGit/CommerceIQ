"""Check that the tools are locked to one customer."""

from datetime import date

import pytest

from commerceiq.database.models import Order
from commerceiq.generation.combined_answerer import make_order_finder
from commerceiq.generation.order_assistant import make_order_tools

MINE = "SS-ORD-2026-000001"
THEIRS = "SS-ORD-2026-000002"


@pytest.fixture
def tools(session):
    """Return the tools of customer 1, by name."""
    for order_id, customer_id in [(MINE, 1), (THEIRS, 2)]:
        session.add(
            Order(
                id=order_id,
                customer_id=customer_id,
                status="Packed",
                placed_on=date(2026, 12, 1),
            )
        )
    session.flush()
    return {tool.name: tool for tool in make_order_tools(session.connection(), 1)}


def test_the_model_cannot_choose_the_customer(tools):
    assert list(tools["get_order"].args) == ["order_id"]
    assert list(tools["get_recent_orders"].args) == []


def test_an_extra_customer_id_changes_nothing(tools):
    request = {"order_id": THEIRS, "customer_id": 2}
    assert tools["get_order"].invoke(request) == "No such order on this account."


def test_the_tools_show_only_my_orders(tools):
    assert "Packed" in tools["get_order"].invoke({"order_id": MINE})
    recent = tools["get_recent_orders"].invoke({})
    assert MINE in recent
    assert THEIRS not in recent


@pytest.mark.parametrize(
    ("question", "found"),
    [
        (f"Can I return {MINE.lower()}?", [MINE]),
        (f"Can I return {THEIRS}?", []),
        (f"Compare {MINE} and {THEIRS}", [MINE]),
        ("Can I return my last order?", [MINE]),
    ],
)
def test_the_order_finder_is_locked_too(tools, session, question, found):
    find = make_order_finder(session.connection(), customer_id=1)
    assert [order.order_id for order in find(question)] == found
