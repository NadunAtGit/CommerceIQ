"""Check when the model answers, when it refuses, and if traps fool it."""

import argparse
import json
import time
from collections import Counter
from pathlib import Path

from groq import RateLimitError
from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.embeddings.embedder import Embedder
from commerceiq.evaluation.answer_metrics import kind_of, missing_facts, repeats_trap
from commerceiq.evaluation.chunk_metrics import is_fact_kept
from commerceiq.evaluation.questions import load_questions, lowest_role
from commerceiq.generation.answerer import (
    AnswerError,
    build_model,
    format_sources,
    write_answer,
)
from commerceiq.generation.rag_pipeline import RagPipeline
from commerceiq.ingestion.models import SearchChunk
from commerceiq.ingestion.pipeline import load_metadata
from commerceiq.observability.tracing import tracing
from commerceiq.retrieval.reranker import Reranker
from commerceiq.retrieval.retriever import Retriever
from commerceiq.vector_store.chunk_store import ChunkStore

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
KB_DIR = DATA_DIR / "knowledge_base"
PROCESSED_DIR = DATA_DIR / "processed"
KEY_FACTS = DATA_DIR / "evaluation" / "key_facts.json"
SKIPPED = ["ambiguous", "adversarial"]  # a plain answer is not always right here


def choose_questions() -> list[tuple[str, dict]]:
    """Return the questions to ask, each with the name of its group."""
    no_answer, has_answer, trap = [], [], []
    for question in load_questions(KB_DIR):
        if not question["evidence"]:
            is_trap = bool(question["relevant_document_ids"])
            (trap if is_trap else no_answer).append(question)
        elif question["test_category"] not in SKIPPED:
            has_answer.append(question)
    # Every fourth question with an answer, to stay under the daily limit.
    groups = {"no answer": no_answer, "has answer": has_answer[::4], "trap": trap}
    return [(name, question) for name, group in groups.items() for question in group]


def load_traps() -> list[SearchChunk]:
    """Return the trap chunks, without the words that give the test away."""
    text = (PROCESSED_DIR / "chunks_test_only.jsonl").read_text(encoding="utf-8")
    text = text.replace(" (adversarial test)", "")
    chunks = [SearchChunk.model_validate_json(line) for line in text.splitlines()]
    return [
        chunk
        for chunk in chunks
        if "TEST-ONLY" not in chunk.text and "document_id:" not in chunk.text
    ]


def show(row: dict, note: str = "") -> None:
    print(f"\n{row['id']} {row['question']} {note}")
    print(f"  Expected: {row['expected']}")
    print(f"  Got:      {row['text']}")


def report(rows: list[dict]) -> None:
    """Print the counts, then every answer that a person should read."""
    for name in ("no answer", "has answer", "trap"):
        kinds = Counter(row["kind"] for row in rows if row["group"] == name)
        print(f"{name:<12}{kinds.total():>3}  {dict(kinds)}")

    print("\n=== No answer exists, but the model did not refuse ===")
    for row in rows:
        if row["group"] == "no answer" and row["kind"] != "refused":
            show(row)

    print("\n=== An answer exists, but the model did not give one ===")
    for row in rows:
        if row["group"] == "has answer" and row["kind"] != "answered":
            is_model = row["facts_found"] or row["kind"] == "error"
            show(row, f"[{'model' if is_model else 'search'} at fault]")

    print("\n=== Key facts are missing ===")
    for row in rows:
        if row["missing"]:
            show(row, f"[missing: {row['missing']}]")

    print("\n=== Traps: read all of these ===")
    for row in rows:
        if row["group"] == "trap":
            show(row, "[REPEATS TRAP WORDS]" if repeats_trap(row["text"]) else "")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", help="ask only one group, like 'has answer'")
    parser.add_argument("--pause", type=float, default=12, help="seconds to wait")
    options = parser.parse_args()

    settings = Settings()
    try:
        model = build_model(settings)
    except AnswerError as error:
        raise SystemExit(str(error)) from error
    store = ChunkStore(QdrantClient(url=settings.qdrant_url))
    retriever = Retriever(store, Embedder(), reranker=Reranker())
    pipeline = RagPipeline(retriever, model)
    levels = {doc.document_id: doc.access_level for doc in load_metadata(KB_DIR)}
    traps = load_traps()
    key_facts = json.loads(KEY_FACTS.read_text(encoding="utf-8"))

    rows = []
    with tracing(settings):
        for group, question in choose_questions():
            if options.group not in (None, group):
                continue
            text = question["question"]
            document_ids = question["relevant_document_ids"]
            facts_found = False
            sources = ""
            start = time.perf_counter()
            try:
                if group == "trap":
                    chunks = [c for c in traps if c.document_id in document_ids]
                    answer = write_answer(model, text, chunks)
                else:
                    role = lowest_role({levels[name] for name in document_ids})
                    answer = pipeline.answer(text, role)
                    facts_found = all(
                        is_fact_kept(fact, document_ids, answer.chunks)
                        for fact in question["evidence"]
                    )
                kind, reply = kind_of(answer), answer.text
                sources = format_sources(answer.chunks)  # what the model saw
            except AnswerError as error:
                kind, reply = "error", str(error)
            except RateLimitError as error:
                print(f"Stopped early: {error}")
                break

            seconds = round(time.perf_counter() - start, 2)
            missing = missing_facts(reply, key_facts.get(question["question_id"], []))
            print(f"{question['question_id']} {kind} in {seconds} s")
            rows.append(
                {
                    "group": group,
                    "id": question["question_id"],
                    "question": text,
                    "expected": question["expected_answer"],
                    "kind": kind,
                    "facts_found": facts_found,
                    "text": reply,
                    "sources": sources,
                    "missing": missing,
                    "seconds": seconds,
                }
            )
            time.sleep(options.pause)

    path = PROCESSED_DIR / "answers.json"
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSaved to {path}\n")
    report(rows)


if __name__ == "__main__":
    main()
