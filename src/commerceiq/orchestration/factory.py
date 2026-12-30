"""Load the heavy parts once, and make a small front desk for each customer."""

from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect_as_reader
from commerceiq.embeddings.embedder import Embedder
from commerceiq.generation.answerer import build_model
from commerceiq.generation.combined_answerer import make_order_finder
from commerceiq.generation.order_assistant import OrderAssistant, make_order_tools
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.memory.conversation import Conversation, connect_to_redis
from commerceiq.memory.rewriter import Rewriter
from commerceiq.orchestration.front_desk import FrontDesk
from commerceiq.orchestration.handover import make_ticket_writer
from commerceiq.orchestration.router import Router
from commerceiq.retrieval.reranker import Reranker
from commerceiq.retrieval.retriever import Retriever
from commerceiq.vector_store.chunk_store import ChunkStore


class FrontDeskFactory:
    """Share the models between all customers, but never their data."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model = build_model(settings)
        small_settings = {"groq_model": settings.groq_router_model}
        small = build_model(settings.model_copy(update=small_settings))
        self._router = Router(small)
        self._rewriter = Rewriter(small)
        self._redis = connect_to_redis(settings.redis_url)
        store = ChunkStore(QdrantClient(url=settings.qdrant_url))
        retriever = Retriever(store, Embedder(), reranker=Reranker())
        self._documents = RagPipeline(retriever, self._model)

    def make(self, customer_id: int, conversation_id: str) -> FrontDesk:
        """Return a front desk that knows only this customer."""
        engine = connect_as_reader(self._settings, customer_id)
        tools = make_order_tools(engine, customer_id)
        return FrontDesk(
            router=self._router,
            documents=self._documents,
            orders=OrderAssistant(self._model, tools),
            order_finder=make_order_finder(engine, customer_id),
            model=self._model,
            write_ticket=make_ticket_writer(engine, customer_id),
            rewriter=self._rewriter,
            conversation=Conversation(self._redis, customer_id, conversation_id),
        )
