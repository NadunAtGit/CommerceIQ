"""Measure how well follow-up questions are completed."""

import json
import time
from pathlib import Path

from groq import APIError
from langsmith import tracing_context

from commerceiq.config.settings import Settings
from commerceiq.generation.answerer import AnswerError, build_model
from commerceiq.memory.conversation import Turn
from commerceiq.memory.rewriter import Rewriter

CASES = Path(__file__).resolve().parents[1] / "data/evaluation/follow_ups.json"
PAUSE = 7  # seconds, to stay under Groq's limit of requests per minute


def main() -> None:
    settings = Settings()
    small = settings.model_copy(update={"groq_model": settings.groq_router_model})
    try:
        rewriter = Rewriter(build_model(small))
    except AnswerError as error:
        raise SystemExit(str(error)) from error
    cases = json.loads(CASES.read_text(encoding="utf-8"))

    right = tested = 0
    with tracing_context(enabled=False):
        for number, case in enumerate(cases):
            if number:
                time.sleep(PAUSE)
            turns = [Turn(*turn) for turn in case["turns"]]
            try:
                complete = rewriter.rewrite(case["question"], turns)
            except APIError as error:
                print(f"NOT TESTED {case['question']}: {type(error).__name__}")
                continue
            tested += 1
            text = complete.lower()
            correct = all(word.lower() in text for word in case["must"]) and not any(
                word.lower() in text for word in case["must_not"]
            )
            right += correct
            print(f"{'ok   ' if correct else 'WRONG'} {case['question']}")
            print(f"      {complete}")
    print(f"\n{right} of {tested} right, {len(cases) - tested} not tested")


if __name__ == "__main__":
    main()
