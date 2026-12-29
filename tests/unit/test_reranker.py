"""Check that the reranker sorts by its own scores, with a fake model."""

from types import SimpleNamespace

from commerceiq.retrieval.reranker import Reranker


class FakeModel:
    """Give a longer text a higher score."""

    def predict(self, pairs, show_progress_bar):
        return [len(text) for _, text in pairs]


SHORT = SimpleNamespace(search_text="fee")
LONG = SimpleNamespace(search_text="The fee is 10%.")


def test_the_best_chunk_comes_first_with_its_new_score():
    results = Reranker(FakeModel()).sort("Fee?", [(SHORT, 0.9), (LONG, 0.1)])
    assert results == [(LONG, 15.0), (SHORT, 3.0)]


def test_no_chunks_stay_no_chunks():
    assert Reranker(FakeModel()).sort("Fee?", []) == []
