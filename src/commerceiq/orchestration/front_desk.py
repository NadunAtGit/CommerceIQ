"""Send every question to the right assistant, with a LangGraph workflow."""

from datetime import date
from typing import Literal, TypedDict

from langchain_core.language_models import BaseChatModel
from langgraph.graph import END, START, StateGraph

from commerceiq.database.orders import OrderSummary
from commerceiq.generation.combined_answerer import (
    OrderFinder,
    build_prompt,
    rule_question,
    write_combined_answer,
)
from commerceiq.generation.date_check import invented_dates
from commerceiq.generation.order_assistant import OrderAssistant
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.ingestion.models import SearchChunk
from commerceiq.memory.conversation import Conversation
from commerceiq.memory.rewriter import Rewriter
from commerceiq.orchestration.handover import SEVERITY, TicketWriter, hand_over
from commerceiq.orchestration.router import Destination, Router
from commerceiq.security.gate import clean_question, refuse

MAX_ATTEMPTS = 2


class State(TypedDict, total=False):
    """The note that travels from step to step. Each step adds something."""

    question: str
    destination: Destination | Literal["blocked"]
    found_orders: list[OrderSummary]
    found_rules: list[SearchChunk]
    today: date
    attempts: int
    problem: str  # empty when the answer is good
    text: str
    citations: dict[int, SearchChunk]


def next_steps(state: State) -> list[str]:
    """Choose the next step. A combined question starts two steps at once."""
    if state["destination"] == "both":
        return ["find_orders", "find_rules"]
    if state["destination"] in SEVERITY:
        return ["hand_over"]
    return [state["destination"]]


def after_check(state: State) -> str:
    """Finish, try again, or hand over to a person."""
    if not state["problem"]:
        return END
    return "combine" if state["attempts"] < MAX_ATTEMPTS else "hand_over"


class FrontDesk:
    """Answer the questions of one signed-in customer."""

    def __init__(
        self,
        router: Router,
        documents: RagPipeline,
        orders: OrderAssistant,
        order_finder: OrderFinder,
        model: BaseChatModel,
        write_ticket: TicketWriter,
        rewriter: Rewriter,
        conversation: Conversation,
    ) -> None:
        self._router = router
        self._documents = documents
        self._orders = orders
        self._order_finder = order_finder
        self._model = model
        self._write_ticket = write_ticket
        self._rewriter = rewriter
        self._conversation = conversation

        graph = StateGraph(State)
        graph.add_node("route", self._route)
        graph.add_node("documents", self._ask_documents)
        graph.add_node("orders", self._ask_orders)
        graph.add_node("find_orders", self._find_orders)
        graph.add_node("find_rules", self._find_rules)
        graph.add_node("combine", self._combine)
        graph.add_node("check", self._check)
        graph.add_node("hand_over", self._hand_over)
        graph.add_node("understand", self._understand)

        graph.add_edge(START, "understand")
        graph.add_edge("understand", "route")
        graph.add_conditional_edges(
            "route",
            next_steps,
            ["documents", "orders", "find_orders", "find_rules", "hand_over"],
        )
        graph.add_edge(["find_orders", "find_rules"], "combine")  # wait for both
        graph.add_edge("combine", "check")
        graph.add_conditional_edges("check", after_check, ["combine", "hand_over", END])
        for last_step in ("documents", "orders", "hand_over"):
            graph.add_edge(last_step, END)
        self._graph = graph.compile()

    def answer(self, question: str) -> State:
        question = clean_question(question)
        if refusal := refuse(question, self._conversation.count_question()):
            return {"question": question, "destination": "blocked", "text": refusal}
        result = self._graph.invoke({"question": question, "today": date.today()})
        self._conversation.add(result["question"], result["text"])
        return result

    def draw(self) -> str:
        """Return the workflow as a Mermaid diagram."""
        return self._graph.get_graph().draw_mermaid()

    def _understand(self, state: State) -> State:
        turns = self._conversation.turns()
        return {"question": self._rewriter.rewrite(state["question"], turns)}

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
            state["today"],
            state.get("problem", ""),
        )
        return {
            "text": answer.text,
            "citations": answer.citations,
            "attempts": state.get("attempts", 0) + 1,
        }

    def _check(self, state: State) -> State:
        """Compare the dates in the answer with everything the model was shown."""
        evidence = build_prompt(
            state["question"],
            state["found_orders"],
            state["found_rules"],
            state["today"],
        )
        invented = invented_dates(state["text"], evidence)
        if not invented:
            return {"problem": ""}
        dates = ", ".join(invented)
        return {"problem": f"These dates are not in the notes or passages: {dates}."}

    def _hand_over(self, state: State) -> State:
        reason = state["destination"]
        if reason not in SEVERITY:  # we came here because the check refused twice
            reason = "no_answer"
        text = hand_over(self._write_ticket, reason, state["question"])
        return {"text": text, "citations": {}}
