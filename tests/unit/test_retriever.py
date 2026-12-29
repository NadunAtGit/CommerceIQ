"""Check that each method calls the right search, with the right role."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from commerceiq.retrieval.retriever import TO_RERANK, Retriever

EMBEDDER = SimpleNamespace(embed_query=lambda question: "vector")


@pytest.mark.parametrize(
    ("method", "search", "query"),
    [
        ("vector", "search", ["vector"]),
        ("words", "search_words", ["Limit?"]),
        ("hybrid", "search_hybrid", ["Limit?", "vector"]),
    ],
)
def test_each_method_uses_its_search(method, search, query):
    store = Mock()
    Retriever(store, EMBEDDER, method).find("Limit?", "customer", limit=3)
    getattr(store, search).assert_called_once_with(*query, "customer", 3, False)
    assert len(store.method_calls) == 1


def test_the_reranker_reads_more_chunks_than_we_return():
    store = Mock()
    store.search_hybrid.return_value = ["a", "b", "c"]
    reranker = SimpleNamespace(sort=lambda question, results: results[::-1])
    retriever = Retriever(store, EMBEDDER, reranker=reranker)
    assert retriever.find("Limit?", "customer", limit=2) == ["c", "b"]
    store.search_hybrid.assert_called_once_with(
        "Limit?", "vector", "customer", TO_RERANK, False
    )


def test_a_question_about_the_past_includes_expired_documents():
    store = Mock()
    Retriever(store, EMBEDDER).find("What was the old policy?", "customer")
    store.search_hybrid.assert_called_once_with(
        "What was the old policy?", "vector", "customer", 5, True
    )
