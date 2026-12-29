"""Notice when a question is about rules that no longer apply."""

import re

MONTHS = (
    "january|february|march|april|may|june|july|august"
    "|september|october|november|december"
)
PAST_SIGNS = re.compile(
    rf"""
    \b(?:expired|legacy|used\ to)\b                          # the expired policy
    | \b(?:old|older|previous|former|earlier)\s+(?:\w+\s+)?  # the old return policy
      (?:polic(?:y|ies)|rules?|versions?|terms)\b
    | \bversion\s+\d                                         # version 1.0
    | \b(?:{MONTHS})\s+20\d\d\b                              # January 2025
    | \b(?:in|before|since|until|during)\s+20\d\d\b          # in 2025
    """,
    re.IGNORECASE | re.VERBOSE,
)


def asks_about_past(question: str) -> bool:
    """Return True if expired documents may hold the answer."""
    return PAST_SIGNS.search(question) is not None
