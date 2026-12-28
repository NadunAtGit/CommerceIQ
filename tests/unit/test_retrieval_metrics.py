"""Check the search scores on small examples with known answers."""

import pytest

from commerceiq.evaluation.retrieval_metrics import (
    find_ranks,
    recall_at,
    reciprocal_rank,
)
from commerceiq.ingestion.models import Chunk

RESULTS = [
    Chunk(chunk_id="1", document_id="OLD", text="Return within 14 days"),
    Chunk(chunk_id="2", document_id="NEW", text="Return within 30 days"),
    Chunk(chunk_id="3", document_id="NEW", text="The fee is 10%"),
]


def test_find_ranks_gives_the_first_position_or_none():
    facts = ["30 days", "10%", "free pickup"]
    assert find_ranks(facts, ["NEW"], RESULTS) == [2, 3, None]


def test_the_right_words_in_the_wrong_document_do_not_count():
    assert find_ranks(["14 days"], ["NEW"], RESULTS) == [None]


def test_recall_counts_facts_inside_the_first_k():
    ranks = [2, 6, None, 1]
    assert recall_at(1, ranks) == pytest.approx(0.25)
    assert recall_at(5, ranks) == pytest.approx(0.5)
    assert recall_at(10, ranks) == pytest.approx(0.75)


def test_reciprocal_rank_uses_the_best_position():
    assert reciprocal_rank([4, 2, None]) == pytest.approx(0.5)
    assert reciprocal_rank([None]) == 0
