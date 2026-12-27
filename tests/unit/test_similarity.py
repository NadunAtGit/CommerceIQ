"""Check the search maths."""

import numpy as np
import pytest

from commerceiq.retrieval.similarity import top_matches


def test_closest_vectors_come_first():
    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])
    matches = top_matches(np.array([0.0, 1.0]), vectors, limit=2)
    assert [row for row, _ in matches] == [1, 2]
    assert matches[0][1] == pytest.approx(1.0)
    assert matches[1][1] == pytest.approx(0.8)


def test_limit_larger_than_the_number_of_vectors():
    vectors = np.array([[1.0, 0.0]])
    assert len(top_matches(np.array([1.0, 0.0]), vectors, limit=5)) == 1
