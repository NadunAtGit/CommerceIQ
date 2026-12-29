"""Read the question and each chunk together, and put the best chunks first."""

from sentence_transformers import CrossEncoder

from commerceiq.vector_store.chunk_store import Results

RERANKER_MODEL = "cross-encoder/ettin-reranker-32m-v1"
MAX_TOKENS = 512  # question and chunk together; longer text is cut off


class Reranker:
    """Load the model once, then use it for many questions."""

    def __init__(self, model: CrossEncoder | None = None) -> None:
        self._model = model or CrossEncoder(RERANKER_MODEL, max_length=MAX_TOKENS)

    def sort(self, question: str, results: Results) -> Results:
        """Return the same chunks, with new scores and the best one first."""
        if not results:
            return []
        pairs = [(question, chunk.search_text) for chunk, _ in results]
        scores = self._model.predict(pairs, show_progress_bar=False)
        rescored = [
            (chunk, float(score))
            for (chunk, _), score in zip(results, scores, strict=True)
        ]
        return sorted(rescored, key=lambda result: result[1], reverse=True)
