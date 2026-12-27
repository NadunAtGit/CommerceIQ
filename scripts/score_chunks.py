"""Compare chunk sizes: how many needed facts survive the cutting?"""

import json
from pathlib import Path

from commerceiq.evaluation.chunk_metrics import is_fact_kept
from commerceiq.ingestion.chunking.table_aware import chunk_table_aware
from commerceiq.ingestion.models import IngestedDocument

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
QUESTIONS = DATA_DIR / "knowledge_base/evaluation/rag_evaluation_questions.json"
SETTINGS = [(25, 0), (50, 0), (50, 10), (100, 0), (100, 20), (200, 0), (200, 40)]


def load_documents() -> list[IngestedDocument]:
    """Read the ingested documents that belong in the search index."""
    paths = sorted((DATA_DIR / "processed" / "documents").glob("*.json"))
    if not paths:
        raise SystemExit("No documents found. Run scripts/ingest.py first.")
    documents = [
        IngestedDocument.model_validate_json(path.read_text(encoding="utf-8"))
        for path in paths
    ]
    return [doc for doc in documents if doc.metadata.include_in_production_index]


def main() -> None:
    documents = load_documents()
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]

    print(f"{'Words':>5}{'Overlap':>9}{'Chunks':>8}{'Facts kept':>12}  Lost in")
    for size, overlap in SETTINGS:
        chunks = [
            chunk
            for document in documents
            for chunk in chunk_table_aware(document, size, overlap)
        ]
        total = 0
        lost = []
        for question in questions:
            for fact in question["evidence"]:
                total += 1
                if not is_fact_kept(fact, question["relevant_document_ids"], chunks):
                    lost.append(question["question_id"])
        kept = f"{total - len(lost)}/{total}"
        print(f"{size:>5}{overlap:>9}{len(chunks):>8}{kept:>12}  {' '.join(lost)}")


if __name__ == "__main__":
    main()
