"""Score extracted text against the expected text."""

import re
from collections import Counter


def word_scores(extracted: str, expected: str) -> tuple[float, float]:
    """Return (precision, recall), comparing words and ignoring their order."""
    found = Counter(re.findall(r"\w+", extracted.lower()))
    wanted = Counter(re.findall(r"\w+", expected.lower()))
    matched = (found & wanted).total()

    precision = matched / found.total() if found else 0.0
    recall = matched / wanted.total() if wanted else 0.0
    return precision, recall


def phrase_recall(extracted: str, expected: str, length: int = 4) -> float:
    """Return the share of expected phrases found with their words in order."""
    found = _phrases(extracted, length)
    wanted = _phrases(expected, length)
    return (found & wanted).total() / wanted.total() if wanted else 0.0


def _phrases(text: str, length: int) -> Counter:
    words = re.findall(r"\w+", text.lower())
    return Counter(zip(*(words[start:] for start in range(length))))


def row_recall(extracted: list[list[str]], expected: list[list[str]]) -> float:
    """Return the share of expected table rows found with every cell correct."""
    found = Counter(tuple(row) for row in extracted)
    wanted = Counter(tuple(row) for row in expected)
    return (found & wanted).total() / wanted.total() if wanted else 0.0
