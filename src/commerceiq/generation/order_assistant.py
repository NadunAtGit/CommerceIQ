"""Answer questions about a customer's own orders, with tools the model may call."""

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import BaseMessage, ToolCall, ToolMessage
from langchain_core.tools import BaseTool, tool
from pydantic import ValidationError
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from commerceiq.database.orders import find_order, recent_orders
from commerceiq.generation.answerer import AnswerError

MAX_ROUNDS = 4  # a model that keeps calling tools must stop at some point

SYSTEM_PROMPT = """You are CommerceIQ, the support assistant of the shop ShopSphere.
You answer questions about the orders of the customer who is signed in.

Rules:
1. Facts about orders come only from the tools. Never guess a status or a date.
2. The tools see only this customer's orders. If they find nothing, say that you
   cannot find that order on this account, and ask to check the number.
3. If the customer gives no order number, look at the recent orders first.
4. Never say when a delivery or refund will arrive, or how long it usually takes,
   unless the tools say so.
5. You can only give information. You cannot cancel, change or refund orders.
   If you are asked to, say so and suggest contacting support.
6. For questions that are not about orders, say you can only help with orders.
7. Answer in short, simple sentences."""


def make_order_tools(engine: Engine, customer_id: int) -> list[BaseTool]:
    """Return tools that are locked to one customer.

    The model reads the function names, the descriptions and the parameters.
    It never sees customer_id, so it cannot change it.
    """

    @tool
    def get_order(order_id: str) -> str:
        """Get the status, dates, items, payments and refunds of one order.

        An order_id looks like SS-ORD-2026-000001.
        """
        with Session(engine) as session:
            order = find_order(session, customer_id, order_id)
        return order.model_dump_json() if order else "No such order on this account."

    @tool
    def get_recent_orders() -> str:
        """Get the five newest orders, with the same details as get_order."""
        with Session(engine) as session:
            orders = recent_orders(session, customer_id)
        if not orders:
            return "There are no orders on this account."
        return "\n".join(order.model_dump_json() for order in orders)

    return [get_order, get_recent_orders]


class OrderAssistant:
    """Let the model call tools until it can answer."""

    def __init__(self, model: BaseChatModel, tools: list[BaseTool]) -> None:
        self._model = model.bind_tools(tools)
        self._tools = {tool.name: tool for tool in tools}

    def answer(self, question: str) -> str:
        messages: list[BaseMessage | tuple[str, str]] = [
            ("system", SYSTEM_PROMPT),
            ("human", question),
        ]
        for _ in range(MAX_ROUNDS):
            reply = self._model.invoke(messages)
            if not reply.tool_calls:
                if text := reply.text.strip():
                    return text
                raise AnswerError("The model returned an empty answer.")
            messages.append(reply)
            messages.extend(self._run(call) for call in reply.tool_calls)
        raise AnswerError(f"The model had no answer after {MAX_ROUNDS} rounds.")

    def _run(self, call: ToolCall) -> ToolMessage:
        """Run one tool. Tell the model about its mistakes, so it can try again."""
        chosen = self._tools.get(call["name"])
        if chosen is None:
            return ToolMessage("This tool does not exist.", tool_call_id=call["id"])
        try:
            return chosen.invoke(call)
        except ValidationError:
            return ToolMessage("The input was wrong.", tool_call_id=call["id"])
