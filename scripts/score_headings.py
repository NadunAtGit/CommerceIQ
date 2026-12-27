"""Check that every fact sits in a chunk that knows its correct section."""

import json

from score_chunks import QUESTIONS, load_documents

from commerceiq.evaluation.chunk_metrics import is_fact_kept
from commerceiq.ingestion.chunking.table_aware import chunk_table_aware


def main() -> None:
    chunks = [
        chunk for document in load_documents() for chunk in chunk_table_aware(document)
    ]
    questions = json.loads(QUESTIONS.read_text(encoding="utf-8"))["questions"]

    total = found = 0
    for question in questions:
        sections = {
            (item["document_id"], item["section"])
            for item in question["relevant_sections"]
        }
        right_chunks = [
            chunk
            for chunk in chunks
            if any((chunk.document_id, name) in sections for name in chunk.heading_path)
        ]
        for fact in question["evidence"]:
            total += 1
            if is_fact_kept(fact, question["relevant_document_ids"], right_chunks):
                found += 1
            else:
                print(f"{question['question_id']}: not under {sections}")
    print(f"Facts in the correct section: {found}/{total}")


if __name__ == "__main__":
    main()
