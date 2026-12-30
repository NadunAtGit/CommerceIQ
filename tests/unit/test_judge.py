"""Check what the judge is asked, with a fake metric instead of a real model."""

import asyncio
from types import SimpleNamespace

import httpx
import pytest
from openai import APIConnectionError

from commerceiq.config.settings import Settings
from commerceiq.evaluation.judge import Judge, JudgeError, build_metric


class FakeMetric:
    """Give a fixed mark, and remember the questions."""

    def __init__(self, mark=2 / 3) -> None:
        self._mark = mark
        self.asked = []

    async def ascore(self, **what):
        self.asked.append(what)
        if isinstance(self._mark, Exception):
            raise self._mark
        return SimpleNamespace(value=self._mark)


def test_faithful_compares_the_answer_with_the_sources():
    metric = FakeMetric()
    assert asyncio.run(Judge(metric).faithful("Q", "our answer", "sources")) == 0.67
    assert metric.asked == [
        {
            "user_input": "Q",
            "response": "our answer",
            "retrieved_contexts": ["sources"],
        }
    ]


def test_an_answer_without_facts_has_no_mark():
    judge = Judge(FakeMetric(float("nan")))
    assert asyncio.run(judge.faithful("Q", "Hello!", "sources")) is None


def test_a_broken_connection_is_a_clear_error():
    request = httpx.Request("POST", "https://example.com")
    judge = Judge(FakeMetric(APIConnectionError(request=request)))
    with pytest.raises(JudgeError):
        asyncio.run(judge.faithful("Q", "A", "sources"))


def test_a_missing_key_is_a_clear_error():
    with pytest.raises(ValueError, match="GROQ_API_KEY"):
        build_metric(Settings(groq_api_key=""))
