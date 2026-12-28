"""Connect the steps: find chunks, then write an answer from them."""

from langchain_core.language_models import BaseChatModel
from langsmith import traceable

from commerceiq.embeddings.embedder import Embedder
from commerceiq.generation.answerer import Answer, write_answer
from commerceiq.ingestion.models import SearchChunk
from commerceiq.vector_store.chunk_store import ChunkStore

Results = list[tuple[SearchChunk, float]]


def summarize(results: Results) -> dict:
    """Keep the trace short: which chunks were found, and how close they were."""
    return {
        "chunks": [
            {"chunk_id": chunk.chunk_id, "score": round(score, 3)}
            for chunk, score in results
        ]
    }


class RagPipeline:
    """Answer questions from the documents that a role may read."""

    def __init__(
        self, store: ChunkStore, embedder: Embedder, model: BaseChatModel
    ) -> None:
        self._store = store
        self._embedder = embedder
        self._model = model

    @traceable(name="find_chunks", run_type="retriever", process_outputs=summarize)
    def find_chunks(self, question: str, role: str, include_expired: bool) -> Results:
        vector = self._embedder.embed_query(question)
        return self._store.search(vector, role=role, include_expired=include_expired)

    @traceable(name="answer_question")
    def answer(self, question: str, role: str, include_expired: bool = False) -> Answer:
        results = self.find_chunks(question, role, include_expired)
        return write_answer(self._model, question, [chunk for chunk, _ in results])
