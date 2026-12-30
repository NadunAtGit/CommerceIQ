"""Compare the last evaluation with our limits. Fails if the bot became worse."""

import json
from pathlib import Path
from statistics import mean

from commerceiq.evaluation.answer_metrics import slowest_of_95_percent

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def load(name: str):
    path = DATA_DIR / name
    if not path.exists():
        raise SystemExit(f"{path.name} is missing. Run the evaluation first.")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    limits = load("evaluation/quality_limits.json")
    answers = [r for r in load("processed/answers.json") if r["group"] == "has answer"]
    if not answers or "seconds" not in answers[0]:
        raise SystemExit("Run this first: score_answers.py --group 'has answer'")
    judged = {(row["text"], row["sources"]) for row in answers}
    marks = [
        row["faithful"]
        for row in load("processed/marks.json")
        if (row["text"], row["sources"]) in judged
    ]
    complete = sum(not row["missing"] for row in answers)
    seconds = slowest_of_95_percent([row["seconds"] for row in answers])

    results = [
        (complete >= limits["answers_with_all_facts"], f"{complete} have all facts"),
        (seconds <= limits["seconds"], f"95% are answered in {seconds:.1f} s or less"),
    ]
    if len(marks) == len(answers):
        faithful = mean(mark for mark in marks if mark is not None)
        results.append((faithful >= limits["faithful"], f"faithful {faithful:.2f}"))
    else:
        note = f"only {len(marks)} of {len(answers)} are judged"
        results.append((False, f"{note}. Run judge_answers.py"))

    for passed, text in results:
        print(f"{'ok  ' if passed else 'FAIL'} {text}")
    if not all(passed for passed, _ in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
