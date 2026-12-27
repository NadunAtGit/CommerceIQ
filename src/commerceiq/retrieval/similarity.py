"""Find the vectors that are closest to a question."""

import numpy as np


def top_matches(
    query_vector: np.ndarray, vectors: np.ndarray, limit: int
) -> list[tuple[int, float]]:
    """Return (row number, score) of the best matches, best first."""
    scores = vectors @ query_vector
    best_rows = np.argsort(-scores)[:limit]
    return [(int(row), float(scores[row])) for row in best_rows]
