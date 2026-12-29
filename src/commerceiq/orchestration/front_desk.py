"""Send every question to the right assistant, with a LangGraph workflow."""

from datetime import date
from typing import TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from commerceiq.database.orders import OrderSummary
from commerceiq.generation.combined_answerer import (
    OrderFinder,
    rule_question,
    write_combined_answer,
)
from commerceiq.generation.order_assistant import OrderAssistant
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.ingestion.models import SearchChunk
from commerceiq.orchestration.router import Destination, Router


class State(TypedDict, total=False):
    """The note that travels from step to step. Each step adds something."""

    question: str
    destination: Destination
    found_orders: list[OrderSummary]
    found_rules: list[SearchChunk]
    text: str
    citations: dict[int, SearchChunk]


def next_steps(state: State) -> list[str]:
    """Choose the next step. A combined question starts two steps at once."""
    if state["destination"] == "both":
        return ["find_orders", "find_rules"]
    return [state["destination"]]


class FrontDesk:
    """Answer the questions of one signed-in customer."""

    def __init__(
        self,
        router: Router,
        documents: RagPipeline,
        orders: OrderAssistant,
        order_finder: OrderFinder,
        model: BaseChatModel,
    ) -> None:
        self._router = router
        self._documents = documents
        self._orders = orders
        self._order_finder = order_finder
        self._model = model

        graph = StateGraph(State)
        graph.add_node("route", self._route)
        graph.add_node("documents", self._ask_documents)
        graph.add_node("orders", self._ask_orders)
        graph.add_node("find_orders", self._find_orders)
        graph.add_node("find_rules", self._find_rules)
        graph.add_node("combine", self._combine)

        graph.add_edge(START, "route")
        graph.add_conditional_edges(
            "route", next_steps, ["documents", "orders", "find_orders", "find_rules"]
        )
        graph.add_edge(["find_orders", "find_rules"], "combine")  # wait for both
        for last_step in ("documents", "orders", "combine"):
            graph.add_edge(last_step, END)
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

    def _find_orders(self, state: State) -> State:
        return {"found_orders": self._order_finder(state["question"])}

    def _find_rules(self, state: State) -> State:
        question = rule_question(state["question"])
        results = self._documents.find_chunks(question, "customer", False)
        return {"found_rules": [chunk for chunk, _ in results]}

    def _combine(self, state: State) -> State:
        answer = write_combined_answer(
            self._model,
            state["question"],
            state["found_orders"],
            state["found_rules"],
            today=date.today(),
        )
        return {"text": answer.text, "citations": answer.citations}
