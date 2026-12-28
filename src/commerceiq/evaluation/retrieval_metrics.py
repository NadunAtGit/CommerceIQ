"""Measure how well search finds the facts that a question needs."""

from commerceiq.evaluation.chunk_metrics import is_fact_kept
from commerceiq.ingestion.models import Chunk


def find_ranks(
    facts: list[str], document_ids: list[str], results: list[Chunk]
) -> list[int | None]:
    """Return the position of the first result that holds each fact.

    Positions start at 1. None means that no result holds the fact.
    """
    ranks = []
    for fact in facts:
        positions = [
            position
            for position, chunk in enumerate(results, start=1)
            if is_fact_kept(fact, document_ids, [chunk])
        ]
        ranks.append(positions[0] if positions else None)
    return ranks


def recall_at(k: int, ranks: list[int | None]) -> float:
    """Return the share of facts found in the first k results."""
    return sum(rank is not None and rank <= k for rank in ranks) / len(ranks)


def reciprocal_rank(ranks: list[int | None]) -> float:
    """Return 1 if the first result is useful, 1/2 for the second, 0 for none."""
    found = [rank for rank in ranks if rank is not None]
    return 1 / min(found) if found else 0.0
