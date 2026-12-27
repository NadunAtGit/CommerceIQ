"""Check the real embedding model. It is downloaded on the first run."""

import numpy as np
import pytest

from commerceiq.embeddings.embedder import Embedder


@pytest.fixture(scope="module")
def embedder():
    return Embedder()


def test_vectors_have_384_numbers_and_length_one(embedder):
    vectors = embedder.embed_documents(["Refund policy", "Shipping rates"])
    assert vectors.shape == (2, 384)
    assert np.linalg.norm(vectors, axis=1) == pytest.approx([1, 1], abs=1e-3)


def test_same_meaning_scores_higher_than_same_words(embedder):
    sentences = ["The device does not switch on.", "Turn left on the main road."]
    vectors = embedder.embed_documents(sentences)
    scores = vectors @ embedder.embed_query("My phone won't turn on")
    assert scores[0] > scores[1]
