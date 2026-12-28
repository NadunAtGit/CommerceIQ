"""Check that the pipeline searches with the right role, using fakes."""

from types import SimpleNamespace

from langchain_core.language_models import FakeListChatModel

from commerceiq.generation.answerer import NO_ANSWER
from commerceiq.generation.rag_pipeline import RagPipeline, summarize


class FakeStore:
    """Remember how it was searched, and find nothing."""

    def search(self, vector, role, include_expired):
        self.searched = (vector, role, include_expired)
        return []


def test_the_role_reaches_the_search():
    store = FakeStore()
    embedder = SimpleNamespace(embed_query=lambda question: f"vector of {question}")
    model = FakeListChatModel(responses=["The model must not be asked."])
    answer = RagPipeline(store, embedder, model).answer("Limit?", "customer")
    assert store.searched == ("vector of Limit?", "customer", False)
    assert answer.text == NO_ANSWER


def test_the_trace_shows_ids_and_scores_only():
    chunk = SimpleNamespace(chunk_id="returns-001", text="Secret text")
    assert summarize([(chunk, 0.81234)]) == {
        "chunks": [{"chunk_id": "returns-001", "score": 0.812}]
    }
