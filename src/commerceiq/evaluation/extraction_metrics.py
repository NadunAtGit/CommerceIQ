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
