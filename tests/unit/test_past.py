"""Check which questions are about rules that no longer apply."""

import pytest

from commerceiq.retrieval.past import asks_about_past


@pytest.mark.parametrize(
    "question",
    [
        "What was the return window in January 2025?",
        "Were Wallet refunds available under the old return policy?",
        "When did version 1.0 stop?",
        "What did the EXPIRED policy say?",
        "What was the fee before 2026?",
    ],
)
def test_questions_about_the_past(question):
    assert asks_about_past(question)


@pytest.mark.parametrize(
    "question",
    [
        "What is the current return period?",
        "Can I trade in my old phone?",
        "What is the status of order SS-ORD-2026-009999?",
        "May I return a gift?",
    ],
)
def test_questions_about_today(question):
    assert not asks_about_past(question)
