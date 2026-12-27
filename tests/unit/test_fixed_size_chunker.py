"""Check the word-count chunker and the fact check that scores it."""

from datetime import date

import pytest

from commerceiq.evaluation.chunk_metrics import is_fact_kept
from commerceiq.ingestion.chunking.fixed_size import chunk_fixed_size, split_words
from commerceiq.ingestion.models import (
    Chunk,
    ContentPart,
    DocumentMetadata,
    IngestedDocument,
)


def make_document(*texts: str) -> IngestedDocument:
    """Build a small document with one page per text."""
    metadata = DocumentMetadata(
        document_id="DOC-1",
        document_name="Test document",
        document_type="policy",
        category="company_policy",
        version="1.0",
        status="active",
        effective_from=date(2026, 1, 1),
        effective_until=None,
        access_level="public",
        filename="test.pdf",
        include_in_production_index=True,
    )
    parts = [ContentPart(text=t, page_number=i) for i, t in enumerate(texts, start=1)]
    return IngestedDocument(metadata=metadata, parts=parts)


def test_neighbouring_pieces_share_the_overlap():
    assert split_words("a b c d e f g", size=4, overlap=1) == ["a b c d", "d e f g"]


def test_short_and_empty_text():
    assert split_words("a b", size=4, overlap=1) == ["a b"]
    assert split_words("", size=4, overlap=1) == []


@pytest.mark.parametrize("overlap", [-1, 4, 5])
def test_wrong_overlap_is_rejected(overlap):
    with pytest.raises(ValueError):
        split_words("a b c", size=4, overlap=overlap)


def test_chunks_know_their_page_and_have_unique_ids():
    chunks = chunk_fixed_size(make_document("a b c", "d"), size=2, overlap=0)
    assert [chunk.text for chunk in chunks] == ["a b", "c", "d"]
    assert [chunk.page_number for chunk in chunks] == [1, 1, 2]
    assert [chunk.chunk_id for chunk in chunks] == [
        "DOC-1-001",
        "DOC-1-002",
        "DOC-1-003",
    ]


def test_a_fact_cut_in_two_is_not_kept():
    whole = Chunk(chunk_id="1", document_id="DOC-1", text="Refunds take\n7 days")
    halves = [
        Chunk(chunk_id="1", document_id="DOC-1", text="Refunds take 7"),
        Chunk(chunk_id="2", document_id="DOC-1", text="days"),
    ]
    assert is_fact_kept("take 7 days", ["DOC-1"], [whole])
    assert not is_fact_kept("take 7 days", ["DOC-1"], halves)
    assert not is_fact_kept("take 7 days", ["DOC-2"], [whole])
    assert is_fact_kept("7 days | refunds", ["DOC-1"], [whole])
