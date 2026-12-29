"""Hand a question over to a person, by writing a ticket."""

import secrets
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from commerceiq.database.models import Ticket
from commerceiq.observability.tracing import hide_private
from commerceiq.security.gate import HOTLINE

# Internal: how urgent each reason is. Never tell the customer the severity.
SEVERITY = {
    "danger": "P1",
    "privacy": "P1",
    "legal": "P2",
    "no_answer": "P3",  # our own answer failed the check
    "person": "P4",
}
FIRST_WORDS = {
    "danger": (
        "Please stop using the product, and unplug it if that is safe. Do not open "
        "it, and do not send it back by courier. If anyone is hurt or something is "
        "burning, call the emergency services first. "
    ),
    "no_answer": "I can't give you a reliable answer to this. ",
}


TicketWriter = Callable[[str, str], str]


def make_ticket_writer(engine: Engine, customer_id: int) -> TicketWriter:
    """Return a function that writes tickets for one customer only."""

    def write(reason: str, question: str) -> str:
        ticket_id = f"SS-TCK-{secrets.token_hex(4).upper()}"
        ticket = Ticket(
            id=ticket_id,
            customer_id=customer_id,
            reason=reason,
            severity=SEVERITY[reason],
            question=hide_private(question),
            created_at=datetime.now(UTC),
        )
        with Session(engine) as session:
            session.add(ticket)
            session.commit()
        return ticket_id

    return write


def hand_over(write_ticket: TicketWriter, reason: str, question: str) -> str:
    """Write a ticket and tell the customer what happens now."""
    try:
        ticket_id = write_ticket(reason, question)
    except SQLAlchemyError:  # the safety advice must reach the customer anyway
        result = f"I could not reach our support team. Please call {HOTLINE}."
    else:
        result = f"I passed this to our support team as ticket {ticket_id}."
        if reason == "danger":
            result += f" Please also call {HOTLINE}."
    return FIRST_WORDS.get(reason, "") + result
