"""Check that chunks carry their context, metadata and token count."""

from pathlib import Path

import pytest

from commerceiq.ingestion.chunking.search_ready import make_search_chunks
from commerceiq.ingestion.models import SearchChunk
from commerceiq.ingestion.pipeline import ingest_document, load_metadata

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"


def count_words(text: str) -> int:
    """Stand in for the real tokenizer, so the tests need no download."""
    return len(text.split())


@pytest.fixture(scope="module")
def old_policy():
    """Return the expired return policy."""
    metadata = {item.document_id: item for item in load_metadata(KB_DIR)}
    return ingest_document(KB_DIR, metadata["SS-POL-RET-001"])


def test_search_text_starts_with_document_version_and_section(old_policy):
    chunks = make_search_chunks(old_policy, count_words)
    window = next(c for c in chunks if c.heading_path[-1] == "2.1 Return window")
    assert window.search_text.startswith(
        "Return Policy (Legacy) (version 1.0, expired)"
        " > 2. Eligibility > 2.1 Return window\n"
    )
    assert window.search_text.endswith(window.text)


def test_every_chunk_carries_the_filter_fields(old_policy):
    for chunk in make_search_chunks(old_policy, count_words):
        assert chunk.metadata.status == "expired"
        assert chunk.metadata.access_level == "public"
        assert chunk.token_count == count_words(chunk.search_text)


def test_a_chunk_above_the_token_limit_is_an_error(old_policy):
    with pytest.raises(ValueError, match="513 tokens"):
        make_search_chunks(old_policy, lambda text: 513)


def test_a_saved_chunk_can_be_read_back(old_policy):
    chunk = make_search_chunks(old_policy, count_words)[0]
    assert SearchChunk.model_validate_json(chunk.model_dump_json()) == chunk
