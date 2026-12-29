"""Measure the search with the evaluation questions."""

import argparse
from collections import defaultdict
from pathlib import Path
from statistics import mean

from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.embeddings.embedder import Embedder
from commerceiq.evaluation.questions import load_questions, lowest_role
from commerceiq.evaluation.retrieval_metrics import (
    find_ranks,
    recall_at,
    reciprocal_rank,
)
from commerceiq.ingestion.pipeline import load_metadata
from commerceiq.retrieval.reranker import Reranker
from commerceiq.retrieval.retriever import METHODS, Retriever
from commerceiq.vector_store.chunk_store import ChunkStore

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"
LIMIT = 10


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-expired", action="store_true")
    parser.add_argument("--method", choices=METHODS, default="hybrid")
    parser.add_argument("--rerank", action="store_true")
    options = parser.parse_args()

    levels = {doc.document_id: doc.access_level for doc in load_metadata(KB_DIR)}
    store = ChunkStore(QdrantClient(url=Settings().qdrant_url))
    reranker = Reranker() if options.rerank else None
    retriever = Retriever(store, Embedder(), options.method, reranker)

    by_category = defaultdict(list)
    missed = []
    for question in load_questions(KB_DIR):
        if not question["evidence"]:
            continue
        document_ids = question["relevant_document_ids"]
        results = retriever.find(
            question["question"],
            role=lowest_role({levels[document_id] for document_id in document_ids}),
            limit=LIMIT,
            include_expired=options.include_expired,
        )
        chunks = [chunk for chunk, _ in results]
        ranks = find_ranks(question["evidence"], document_ids, chunks)
        by_category[question["test_category"]].append(ranks)
        if recall_at(5, ranks) < 1:
            missed.append(f"  {question['question_id']} {ranks} {question['question']}")

    print(
        f"{'Category':<20}{'Questions':>10}{'Recall@1':>10}{'@5':>7}{'@10':>7}{'MRR':>7}"
    )
    everything = [ranks for group in by_category.values() for ranks in group]
    for name, group in [*sorted(by_category.items()), ("ALL", everything)]:
        recalls = [mean(recall_at(k, ranks) for ranks in group) for k in (1, 5, 10)]
        mrr = mean(reciprocal_rank(ranks) for ranks in group)
        print(
            f"{name:<20}{len(group):>10}{recalls[0]:>10.2f}{recalls[1]:>7.2f}"
            f"{recalls[2]:>7.2f}{mrr:>7.2f}"
        )
    print(f"\nNot fully found in the first 5 ({len(missed)}):")
    print("\n".join(missed))


if __name__ == "__main__":
    main()
