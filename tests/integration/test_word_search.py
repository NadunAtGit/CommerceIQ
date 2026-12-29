"""Check the word search on the real Qdrant, in a collection of its own."""

from datetime import date

import numpy as np
import pytest
from qdrant_client import QdrantClient
from qdrant_client.http.exceptions import ResponseHandlingException

from commerceiq.config.settings import Settings
from commerceiq.ingestion.models import DocumentMetadata, SearchChunk
from commerceiq.vector_store.chunk_store import ChunkStore

TEST_COLLECTION = "test_word_search"


def make_chunk(name: str, text: str, access_level: str) -> SearchChunk:
    metadata = DocumentMetadata(
        document_id=name,
        document_name=name,
        document_type="policy",
        category="company_policy",
        version="1.0",
        status="active",
        effective_from=date(2026, 1, 1),
        effective_until=None,
        access_level=access_level,
        filename=f"{name}.pdf",
        include_in_production_index=True,
    )
    return SearchChunk(
        chunk_id=name,
        document_id=name,
        text=text,
        search_text=text,
        token_count=1,
        metadata=metadata,
    )


CHUNKS = [
    make_chunk("stores", "There are no retail stores.", "public"),
    make_chunk("delivery", "The delivery is free.", "public"),
    make_chunk("limits", "The approval limit is LKR 50,000.", "restricted"),
]


@pytest.fixture(scope="module")
def store():
    client = QdrantClient(url=Settings().qdrant_url)
    try:
        client.get_collections()
    except ResponseHandlingException:
        pytest.skip("Qdrant is not running. Start it with: docker compose up -d")
    store = ChunkStore(client, TEST_COLLECTION)
    store.rebuild(CHUNKS, np.eye(3))
    yield store
    client.delete_collection(TEST_COLLECTION)


def test_finds_the_chunk_with_the_words(store):
    results = store.search_words("Do you have retail stores?", "customer")
    assert [chunk.chunk_id for chunk, _ in results] == ["stores"]


def test_common_words_do_not_count(store):
    assert store.search_words("Is the there no", "customer") == []


def test_hides_what_the_role_may_not_see(store):
    question = "What is the approval limit?"
    assert store.search_words(question, "customer") == []
    assert len(store.search_words(question, "senior_agent")) == 1


def test_other_forms_of_a_word_match(store):
    results = store.search_words("Which limits need approvals?", "senior_agent")
    assert [chunk.chunk_id for chunk, _ in results] == ["limits"]


def test_hybrid_rewards_a_chunk_that_both_searches_like(store):
    # The meaning is closest to "stores", and the words match only "stores".
    results = store.search_hybrid("retail stores", np.eye(3)[0], "customer")
    assert [chunk.chunk_id for chunk, _ in results] == ["stores", "delivery"]


def test_hybrid_hides_what_the_role_may_not_see(store):
    # Both the meaning and the words point straight at the restricted chunk.
    results = store.search_hybrid("approval limit", np.eye(3)[2], "customer")
    assert "limits" not in [chunk.chunk_id for chunk, _ in results]
