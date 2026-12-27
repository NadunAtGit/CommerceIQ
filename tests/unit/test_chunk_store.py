"""Check that search never returns chunks the reader may not see."""

from datetime import date

import numpy as np
import pytest
from qdrant_client import QdrantClient

from commerceiq.ingestion.models import DocumentMetadata, SearchChunk
from commerceiq.vector_store.chunk_store import ChunkStore


def make_chunk(name: str, access_level: str, status: str = "active") -> SearchChunk:
    metadata = DocumentMetadata(
        document_id=name,
        document_name=name,
        document_type="policy",
        category="company_policy",
        version="1.0",
        status=status,
        effective_from=date(2026, 1, 1),
        effective_until=None,
        access_level=access_level,
        filename=f"{name}.pdf",
        include_in_production_index=True,
    )
    return SearchChunk(
        chunk_id=name,
        document_id=name,
        text=name,
        search_text=name,
        token_count=1,
        metadata=metadata,
    )


CHUNKS = [
    make_chunk("restricted", "restricted"),
    make_chunk("internal", "internal"),
    make_chunk("expired", "public", status="expired"),
    make_chunk("public", "public"),
]
# The question points straight at the restricted chunk, and least at the public one.
VECTORS = np.array([[1.0, 0.0], [0.9, 0.1], [0.8, 0.2], [0.1, 0.9]])
QUESTION = np.array([1.0, 0.0])


@pytest.fixture
def store():
    """Return a filled store that lives in memory, so no server is needed."""
    store = ChunkStore(QdrantClient(":memory:"))
    assert store.rebuild(CHUNKS, VECTORS) == 4
    return store


@pytest.mark.parametrize(
    ("role", "expected"),
    [
        ("customer", ["public"]),
        ("agent", ["internal", "public"]),
        ("senior_agent", ["restricted", "internal", "public"]),
    ],
)
def test_each_role_sees_only_its_chunks(store, role, expected):
    found = [chunk.chunk_id for chunk, _ in store.search(QUESTION, role)]
    assert found == expected


def test_filter_runs_before_the_limit(store):
    results = store.search(QUESTION, "customer", limit=1)
    assert [chunk.chunk_id for chunk, _ in results] == ["public"]


def test_expired_chunks_only_on_request(store):
    results = store.search(QUESTION, "customer", include_expired=True)
    assert [chunk.chunk_id for chunk, _ in results] == ["expired", "public"]


def test_unknown_role_is_refused(store):
    with pytest.raises(PermissionError):
        store.search(QUESTION, "admin")


def test_rebuild_does_not_leave_old_chunks(store):
    assert store.rebuild(CHUNKS[:1], VECTORS[:1]) == 1
