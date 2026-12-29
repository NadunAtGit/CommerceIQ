"""Check that the pipeline searches with the right role, using fakes."""

from types import SimpleNamespace

from langchain_core.language_models import FakeListChatModel

from commerceiq.generation.answerer import NO_ANSWER
from commerceiq.generation.rag_pipeline import RagPipeline, summarize


class FakeRetriever:
    """Remember how it was asked, and find nothing."""

    def find(self, question, role, include_expired):
        self.asked = (question, role, include_expired)
        return []


def test_the_role_reaches_the_search():
    retriever = FakeRetriever()
    model = FakeListChatModel(responses=["The model must not be asked."])
    answer = RagPipeline(retriever, model).answer("Limit?", "customer")
    assert retriever.asked == ("Limit?", "customer", False)
    assert answer.text == NO_ANSWER


def test_the_trace_shows_ids_and_scores_only():
    chunk = SimpleNamespace(chunk_id="returns-001", text="Secret text")
    assert summarize([(chunk, 0.81234)]) == {
        "chunks": [{"chunk_id": "returns-001", "score": 0.812}]
    }
