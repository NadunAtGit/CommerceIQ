"""Check that each method calls the right search, with the right role."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from commerceiq.retrieval.retriever import Retriever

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
