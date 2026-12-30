"""Ask anything as one customer. The customer number stands in for a login."""

import argparse

from groq import APIError
from langsmith import tracing_context
from sqlalchemy.exc import SQLAlchemyError

from commerceiq.config.settings import Settings
from commerceiq.generation.answerer import AnswerError
from commerceiq.memory.conversation import new_session_id
from commerceiq.orchestration.factory import FrontDeskFactory


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customer", type=int, required=True)
    parser.add_argument("--session", help="continue an earlier conversation")
    parser.add_argument("--draw", action="store_true", help="print the workflow")
    options = parser.parse_args()
    session_id = options.session or new_session_id()

    try:
        desk = FrontDeskFactory(Settings()).make(options.customer, session_id)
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
