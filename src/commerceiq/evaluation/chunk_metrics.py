"""Measure whether chunks keep the facts that questions need."""

from commerceiq.ingestion.models import Chunk


def normalise(text: str) -> str:
    """Ignore capital letters and line breaks when comparing."""
    return " ".join(text.lower().split())


def is_fact_kept(fact: str, document_ids: list[str], chunks: list[Chunk]) -> bool:
    """Return True if one chunk of a relevant document holds the whole fact.

    A fact from a table is written as 'cell | cell', and every cell must be there.
    """
    pieces = [normalise(piece) for piece in fact.split("|")]
    return any(
        all(piece in normalise(chunk.text) for piece in pieces)
        for chunk in chunks
        if chunk.document_id in document_ids
    )
