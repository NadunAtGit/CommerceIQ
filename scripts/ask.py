"""Ask CommerceIQ a question and get an answer with its sources."""

import argparse

from groq import APIError
from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.embeddings.embedder import Embedder
from commerceiq.generation.answerer import AnswerError, build_model
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.ingestion.models import SearchChunk
from commerceiq.observability.tracing import tracing
from commerceiq.retrieval.reranker import Reranker
from commerceiq.retrieval.retriever import Retriever
from commerceiq.security.access import ROLE_ACCESS
from commerceiq.vector_store.chunk_store import ChunkStore


def describe(chunk: SearchChunk) -> str:
    """Return the document, section and page of a chunk."""
    place = chunk.search_text.splitlines()[0]
    return f"{place}, page {chunk.page_number}" if chunk.page_number else place


def answer_questions(pipeline: RagPipeline, role: str, include_expired: bool) -> None:
    """Answer typed questions until the person presses Enter."""
    while question := input("\nQuestion (press Enter to stop): ").strip():
        try:
            answer = pipeline.answer(question, role, include_expired)
        except (AnswerError, APIError) as error:
            print(f"No answer: {type(error).__name__}: {error}")
            continue

        print(f"\n{answer.text}\n")
        for number, chunk in answer.citations.items():
            print(f"  [{number}] {describe(chunk)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=ROLE_ACCESS, default="customer")
    parser.add_argument("--include-expired", action="store_true")
    options = parser.parse_args()

    settings = Settings()
    try:
        model = build_model(settings)
    except AnswerError as error:
        raise SystemExit(str(error)) from error
    store = ChunkStore(QdrantClient(url=settings.qdrant_url))
    retriever = Retriever(store, Embedder(), reranker=Reranker())
    pipeline = RagPipeline(retriever, model)
    print(f"You are asking as: {options.role}")
    print(f"Tracing: {'on' if settings.langsmith_tracing else 'off'}")

    with tracing(settings):
        answer_questions(pipeline, options.role, options.include_expired)


if __name__ == "__main__":
    main()
