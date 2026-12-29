"""Send every question to the right assistant, with a LangGraph workflow."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from commerceiq.generation.order_assistant import OrderAssistant
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.ingestion.models import SearchChunk
from commerceiq.orchestration.router import DESTINATIONS, Destination, Router

NOT_YET = "This needs your order and our rules together. I cannot combine them yet."


class State(TypedDict, total=False):
    """The note that travels from step to step. Each step adds something."""

    question: str
    destination: Destination
    text: str
    citations: dict[int, SearchChunk]


class FrontDesk:
    """Answer the questions of one signed-in customer."""

    def __init__(
        self, router: Router, documents: RagPipeline, orders: OrderAssistant
    ) -> None:
        self._router = router
        self._documents = documents
        self._orders = orders

        graph = StateGraph(State)
        graph.add_node("route", self._route)
        graph.add_node("documents", self._ask_documents)
        graph.add_node("orders", self._ask_orders)
        graph.add_node("both", self._ask_both)
        graph.add_edge(START, "route")
        graph.add_conditional_edges(
            "route", lambda state: state["destination"], list(DESTINATIONS)
        )
        for destination in DESTINATIONS:
            graph.add_edge(destination, END)
        self._graph = graph.compile()

    def answer(self, question: str) -> State:
        return self._graph.invoke({"question": question})

    def draw(self) -> str:
        """Return the workflow as a Mermaid diagram."""
        return self._graph.get_graph().draw_mermaid()

    def _route(self, state: State) -> State:
        return {"destination": self._router.choose(state["question"])}

    def _ask_documents(self, state: State) -> State:
        answer = self._documents.answer(state["question"], role="customer")
        return {"text": answer.text, "citations": answer.citations}

    def _ask_orders(self, state: State) -> State:
        return {"text": self._orders.answer(state["question"])}

    def _ask_both(self, state: State) -> State:
        return {"text": NOT_YET}
