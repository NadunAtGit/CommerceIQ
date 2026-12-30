"""Let a second model judge the saved answers, or test the judge itself."""

import argparse
import asyncio
import json
from pathlib import Path
from statistics import mean

from commerceiq.config.settings import Settings
from commerceiq.evaluation.judge import Judge, JudgeError, build_metric

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
CHECKS = DATA_DIR / "evaluation" / "judge_checks.json"
ANSWERS = DATA_DIR / "processed" / "answers.json"
MARKS = DATA_DIR / "processed" / "marks.json"


def load(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


async def check_judge(judge: Judge, pause: float) -> None:
    """Give the judge answers that we know are good or bad."""
    right = 0
    checks = load(CHECKS)
    for check in checks:
        mark = await judge.faithful(
            check["question"], check["answer"], check["sources"]
        )
        correct = ("good" if mark == 1 else "bad") == check["faithful"]
        right += correct
        print(f"{'ok   ' if correct else 'WRONG'} {mark} {check['answer']}")
        await asyncio.sleep(pause)
    print(f"\nThe judge is right in {right} of {len(checks)} cases")


async def judge_answers(judge: Judge, pause: float) -> None:
    """Judge what is not judged yet, and save after every answer."""
    rows = [row for row in load(ANSWERS) if row["group"] == "has answer"]
    if not rows or "sources" not in rows[0]:
        raise SystemExit("Run this first: score_answers.py --group 'has answer'")
    done = {(row["id"], row["text"], row["sources"]): row for row in load(MARKS)}
    judged = []
    for row in rows:
        old = done.get((row["id"], row["text"], row["sources"]))
        if old:
            judged.append({**row, "faithful": old["faithful"]})
            continue
        mark = None
        if row["kind"] == "answered":
            try:
                mark = await judge.faithful(
                    row["question"], row["text"], row["sources"]
                )
            except JudgeError as error:
                print(f"Stopped at {row['id']}: {error}")
                print("Run the script again later. It continues from here.")
                break
            await asyncio.sleep(pause)
        print(f"{row['id']} {mark}")
        judged.append({**row, "faithful": mark})
        MARKS.write_text(
            json.dumps(judged, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    report(judged, len(rows))


def report(judged: list[dict], total: int) -> None:
    """Print the average, and every answer that a person should read."""
    marks = [row["faithful"] for row in judged if row["faithful"] is not None]
    for row in judged:
        if row["faithful"] is not None and row["faithful"] < 1:
            print(f"\n{row['id']} faithful {row['faithful']}: {row['question']}")
            print(f"  Got: {row['text']}")
    print(f"\n{len(judged)} of {total} answers judged")
    if marks:
        print(f"faithful: {mean(marks):.2f} on average, {marks.count(1)} are perfect")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="test the judge itself")
    parser.add_argument("--pause", type=float, default=22, help="seconds to wait")
    options = parser.parse_args()
    try:
        judge = Judge(build_metric(Settings()))
    except ValueError as error:
        raise SystemExit(str(error)) from error
    work = check_judge if options.check else judge_answers
    try:
        asyncio.run(work(judge, options.pause))
    except JudgeError as error:
        raise SystemExit(f"The judge did not answer: {error}") from error


if __name__ == "__main__":
    main()
