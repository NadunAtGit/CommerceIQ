"""Find the chunks for a question, with the search method of your choice."""

from typing import Literal, get_args

from commerceiq.embeddings.embedder import Embedder
from commerceiq.vector_store.chunk_store import ChunkStore, Results

Method = Literal["vector", "words", "hybrid"]
METHODS = get_args(Method)


class Retriever:
    """Turn a question into a list of chunks, best first."""

    def __init__(
        self, store: ChunkStore, embedder: Embedder, method: Method = "hybrid"
    ) -> None:
        self._store = store
        self._embedder = embedder
        self._method = method

    def find(
        self, question: str, role: str, limit: int = 5, include_expired: bool = False
    ) -> Results:
        """Return the best chunks that this role may read."""
        if self._method == "words":
            return self._store.search_words(question, role, limit, include_expired)

        vector = self._embedder.embed_query(question)
        if self._method == "vector":
            return self._store.search(vector, role, limit, include_expired)
        return self._store.search_hybrid(question, vector, role, limit, include_expired)
