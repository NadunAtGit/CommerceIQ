"""Ask about orders as one customer. The customer number stands in for a login."""

import argparse

from groq import APIError
from langsmith import tracing_context
from sqlalchemy.exc import SQLAlchemyError

from commerceiq.config.settings import Settings
from commerceiq.database.connection import connect_as_reader
from commerceiq.generation.answerer import AnswerError, build_model
from commerceiq.generation.order_assistant import OrderAssistant, make_order_tools


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", type=int, required=True)
    customer_id = parser.parse_args().customer

    settings = Settings()
    try:
        model = build_model(settings)
        engine = connect_as_reader(settings, customer_id)
    except (AnswerError, ValueError) as error:
        raise SystemExit(str(error)) from error
    assistant = OrderAssistant(model, make_order_tools(engine, customer_id))
    print(f"You are signed in as customer {customer_id}")

    with tracing_context(enabled=False):  # order details stay out of LangSmith
        while question := input("\nQuestion (press Enter to stop): ").strip():
            try:
                print(f"\n{assistant.answer(question)}")
            except SQLAlchemyError:
                print("No answer: the order database does not respond.")
            except (AnswerError, APIError) as error:
                print(f"No answer: {type(error).__name__}: {error}")


if __name__ == "__main__":
    main()
