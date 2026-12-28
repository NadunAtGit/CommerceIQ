"""Send a record of each answer to LangSmith, with personal details hidden."""

import re
from collections.abc import Iterator
from contextlib import contextmanager

from langsmith import Client, tracing_context
from langsmith.address import agent_address
from langsmith.anonymizer import create_anonymizer

from commerceiq.config.settings import Settings

PRIVATE = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
    (re.compile(r"\b\d{4}(?:[ -]?\d{4}){3}\b"), "<card>"),
    (re.compile(r"(?:\+94|\b0)[ -]?\d{2}[ -]?\d{3}[ -]?\d{4}\b"), "<phone>"),
]


def hide_private(text: str) -> str:
    """Replace emails, card numbers and Sri Lankan phone numbers."""
    for pattern, label in PRIVATE:
        text = pattern.sub(label, text)
    return text


@contextmanager
def tracing(settings: Settings) -> Iterator[None]:
    """Trace everything inside this block, if tracing is on in the settings."""
    if not settings.langsmith_tracing:
        with tracing_context(enabled=False):
            yield
        return

    key = settings.langsmith_api_key.get_secret_value()
    if not key:
        raise ValueError("LANGSMITH_TRACING is true, but LANGSMITH_API_KEY is empty.")
    client = Client(
        api_url=settings.langsmith_endpoint,
        api_key=key,
        anonymizer=create_anonymizer(lambda text, path: hide_private(text)),
    )
    address = agent_address(settings.langsmith_agent_id, settings.app_env)
    try:
        with tracing_context(enabled=True, client=client, address=address):
            yield
    finally:
        client.flush(timeout=10)  # send what is still waiting before we exit
