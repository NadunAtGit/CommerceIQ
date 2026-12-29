"""Check what the customer hears when a person takes over."""

import pytest
from sqlalchemy.exc import OperationalError

from commerceiq.orchestration.handover import HOTLINE, SEVERITY, hand_over


def write_ticket(reason, question) -> str:
    return "SS-TCK-1234ABCD"


def broken_database(reason, question) -> str:
    raise OperationalError("INSERT", {}, Exception("connection refused"))


@pytest.mark.parametrize("reason", SEVERITY)
def test_the_customer_gets_a_ticket_but_not_the_severity(reason):
    text = hand_over(write_ticket, reason, "Help")
    assert "SS-TCK-1234ABCD" in text
    assert SEVERITY[reason] not in text


def test_safety_advice_does_not_need_the_database():
    text = hand_over(broken_database, "danger", "It is smoking")
    assert "stop using the product" in text
    assert HOTLINE in text
    assert "ticket" not in text
