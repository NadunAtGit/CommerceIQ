"""Let a second model judge the answers, with RAGAS."""

import math
import os

from instructor.core import InstructorRetryException
from openai import APIError, AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness

from commerceiq.config.settings import Settings

GROQ_URL = "https://api.groq.com/openai/v1"  # Groq understands OpenAI's format


class JudgeError(Exception):
    """Raised when the judge gives no usable mark."""


def build_metric(settings: Settings, url: str = GROQ_URL) -> Faithfulness:
    """Return the RAGAS metric, with the judge model from the settings."""
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"  # send no usage data to RAGAS
    key = settings.groq_api_key.get_secret_value()
    if not key:
        raise ValueError("GROQ_API_KEY is empty. Add your key to the .env file.")
    model = llm_factory(
        settings.groq_judge_model,
        client=AsyncOpenAI(api_key=key, base_url=url, timeout=60),
        temperature=0,
        max_tokens=2000,
        reasoning_effort="none",
        extra_body={"reasoning_format": "hidden"},
    )
    return Faithfulness(llm=model)


class Judge:
    """Give an answer a mark between 0 and 1."""

    def __init__(self, metric: Faithfulness) -> None:
        self._metric = metric

    async def faithful(self, question: str, answer: str, sources: str) -> float | None:
        """Return which part of the answer is supported by the sources.

        The result is None if the answer contains no facts.
        """
        try:
            result = await self._metric.ascore(
                user_input=question, response=answer, retrieved_contexts=[sources]
            )
        except (InstructorRetryException, APIError) as error:
            raise JudgeError(str(error)[:300]) from error
        return None if math.isnan(result.value) else round(result.value, 2)
