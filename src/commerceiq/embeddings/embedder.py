"""Turn text into vectors: lists of numbers that describe its meaning."""

import numpy as np
from sentence_transformers import SentenceTransformer

from commerceiq.ingestion.chunking.search_ready import EMBEDDING_MODEL

# BGE was trained with this sentence in front of questions, but not of documents.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


class Embedder:
    """Load the model once, then use it for many texts."""

    def __init__(self) -> None:
        self._model = SentenceTransformer(EMBEDDING_MODEL)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Return one row of numbers per text."""
        return self._model.encode(texts, normalize_embeddings=True)

    def embed_query(self, question: str) -> np.ndarray:
        """Return the vector of one question."""
        return self._model.encode(QUERY_PREFIX + question, normalize_embeddings=True)
