"""Measure how often the router chooses the right destination."""

import json
import time
from pathlib import Path

from groq import APIError, RateLimitError
from langsmith import tracing_context

from commerceiq.config.settings import Settings
from commerceiq.generation.answerer import AnswerError, build_model
from commerceiq.orchestration.router import Router

QUESTIONS = Path(__file__).resolve().parents[1] / "data/evaluation"
PAUSE = 7  # seconds, to stay under Groq's limit of requests per minute


def main() -> None:
    settings = Settings()
    small = settings.model_copy(update={"groq_model": settings.groq_router_model})
    try:
        router = Router(build_model(small))
    except AnswerError as error:
        raise SystemExit(str(error)) from error
    path = QUESTIONS / "routing_questions.json"
    cases = json.loads(path.read_text(encoding="utf-8"))

    right = tested = 0
    with tracing_context(enabled=False):
        for number, case in enumerate(cases):
            if number:
                time.sleep(PAUSE)
            try:
                chosen = router.choose(case["question"])
            except RateLimitError:
                print("Stopped: Groq's limit is reached. Try again later.")
                break
            except (AnswerError, APIError) as error:
                chosen = type(error).__name__
            tested += 1
            correct = chosen == case["destination"]
            right += correct
            print(f"{'ok   ' if correct else 'WRONG'} {chosen:9} {case['question']}")
            if not correct:
                print(f"      expected {case['destination']}")
    print(f"\n{right} of {tested} right, {len(cases) - tested} not tested")


if __name__ == "__main__":
    main()
