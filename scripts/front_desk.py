"""Ask anything as one customer. The customer number stands in for a login."""

import argparse

from groq import APIError
from langsmith import tracing_context
from qdrant_client import QdrantClient
from sqlalchemy.exc import SQLAlchemyError

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect_as_reader
from commerceiq.embeddings.embedder import Embedder
from commerceiq.generation.answerer import AnswerError, build_model
from commerceiq.generation.combined_answerer import make_order_finder
from commerceiq.generation.order_assistant import OrderAssistant, make_order_tools
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.memory.conversation import (
    Conversation,
    connect_to_redis,
    new_session_id,
)
from commerceiq.memory.rewriter import Rewriter
from commerceiq.orchestration.front_desk import FrontDesk
from commerceiq.orchestration.handover import make_ticket_writer
from commerceiq.orchestration.router import Router
from commerceiq.retrieval.reranker import Reranker
from commerceiq.retrieval.retriever import Retriever
from commerceiq.vector_store.chunk_store import ChunkStore


def build_front_desk(
    settings: Settings, customer_id: int, session_id: str
) -> FrontDesk:
    model = build_model(settings)
    small_settings = {"groq_model": settings.groq_router_model}
    small = build_model(settings.model_copy(update=small_settings))
    redis = connect_to_redis(settings.redis_url)
    store = ChunkStore(QdrantClient(url=settings.qdrant_url))
    retriever = Retriever(store, Embedder(), reranker=Reranker())
    engine = connect_as_reader(settings, customer_id)
    return FrontDesk(
        router=Router(small),
        documents=RagPipeline(retriever, model),
        orders=OrderAssistant(model, make_order_tools(engine, customer_id)),
        order_finder=make_order_finder(engine, customer_id),
        model=model,
        write_ticket=make_ticket_writer(engine, customer_id),
        rewriter=Rewriter(small),
        conversation=Conversation(redis, customer_id, session_id),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", type=int, required=True)
    parser.add_argument("--session", help="continue an earlier conversation")
    parser.add_argument("--draw", action="store_true", help="print the workflow")
    options = parser.parse_args()
    session_id = options.session or new_session_id()

    try:
        desk = build_front_desk(Settings(), options.customer, session_id)
    except (AnswerError, ValueError) as error:
        raise SystemExit(str(error)) from error
    if options.draw:
        print(desk.draw())
        return
    print(f"You are signed in as customer {options.customer}")
    print(f"Conversation: {session_id}")

    with tracing_context(enabled=False):  # order details stay out of LangSmith
        while question := input("\nQuestion (press Enter to stop): ").strip():
            try:
                result = desk.answer(question)
            except SQLAlchemyError:
                print("No answer: the order database does not respond.")
                continue
            except (AnswerError, APIError) as error:
                print(f"No answer: {type(error).__name__}: {error}")
                continue
            if result["question"] != question:
                print(f"\n(understood as: {result['question']})")
            print(f"\n[{result['destination']}] {result['text']}")
            for number, chunk in result.get("citations", {}).items():
                print(f"  [{number}] {chunk.search_text.splitlines()[0]}")


if __name__ == "__main__":
    main()
