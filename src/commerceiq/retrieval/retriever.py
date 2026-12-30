"""Find the chunks for a question, with the search method of your choice."""

from threading import Lock
from typing import Literal, get_args

from commerceiq.embeddings.embedder import Embedder
from commerceiq.retrieval.past import asks_about_past
from commerceiq.retrieval.reranker import Reranker
from commerceiq.vector_store.chunk_store import ChunkStore, Results

Method = Literal["vector", "words", "hybrid"]
METHODS = get_args(Method)
TO_RERANK = 20  # how many chunks the reranker reads


class Retriever:
    """Turn a question into a list of chunks, best first."""

    def __init__(
        self,
        store: ChunkStore,
        embedder: Embedder,
        method: Method = "hybrid",
        reranker: Reranker | None = None,
    ) -> None:
        self._store = store
        self._embedder = embedder
        self._method = method
        self._reranker = reranker
        self._lock = Lock()  # the local models cannot serve two people at once

    def find(
        self, question: str, role: str, limit: int = 8, include_expired: bool = False
    ) -> Results:
        """Return the best chunks that this role may read."""
        include_expired = include_expired or asks_about_past(question)
        with self._lock:
            if self._reranker is None:
                return self._search(question, role, limit, include_expired)
            candidates = self._search(question, role, TO_RERANK, include_expired)
            return self._reranker.sort(question, candidates)[:limit]

    def _search(
        self, question: str, role: str, limit: int, include_expired: bool
    ) -> Results:
        if self._method == "words":
            return self._store.search_words(question, role, limit, include_expired)

        vector = self._embedder.embed_query(question)
        if self._method == "vector":
            return self._store.search(vector, role, limit, include_expired)
        return self._store.search_hybrid(question, vector, role, limit, include_expired)
