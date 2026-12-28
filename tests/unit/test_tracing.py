"""Check what a trace may contain, and when tracing is on."""

import pytest
from langsmith import get_current_run_tree, traceable

from commerceiq.config.settings import Settings
from commerceiq.observability.tracing import hide_private, tracing


@traceable
def is_traced() -> bool:
    return get_current_run_tree() is not None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Mail me at nimal.p@example.com.", "Mail me at <email>."),
        ("Call 077 123 4567 today", "Call <phone> today"),
        ("Call +94771234567 today", "Call <phone> today"),
        ("My card is 4111 1111 1111 1111", "My card is <card>"),
    ],
)
def test_private_details_are_hidden(text, expected):
    assert hide_private(text) == expected


def test_prices_and_product_codes_stay():
    text = "The SS-EL-403 weighs 34 kg and costs LKR 125,000 since 2026-03-01."
    assert hide_private(text) == text


def test_tracing_off_records_nothing():
    with tracing(Settings(langsmith_tracing=False)):
        assert not is_traced()


def test_tracing_without_a_key_is_an_error():
    settings = Settings(langsmith_tracing=True, langsmith_api_key="")
    with pytest.raises(ValueError, match="LANGSMITH_API_KEY"), tracing(settings):
        pass
