"""Check a question before any model, search or database sees it."""

import unicodedata

MAX_LENGTH = 1000
MAX_PER_MINUTE = 10
HOTLINE = "+94 11 000 4567"
TOO_LONG = f"Please ask a shorter question, with at most {MAX_LENGTH} characters."
TOO_MANY = (
    f"Please wait a minute before you ask again. If it is urgent, call {HOTLINE}."
)

HYPHENS = str.maketrans("\u2010\u2011\u2012\u2013\u2212", "-----")


def clean_question(text: str) -> str:
    """Use normal letters and hyphens, and remove invisible characters."""
    text = unicodedata.normalize("NFKC", text).translate(HYPHENS)
    visible = (
        " " if char.isspace() else char
        for char in text
        if char.isspace() or unicodedata.category(char)[0] != "C"
    )
    return " ".join("".join(visible).split())


def refuse(question: str, count: int) -> str | None:
    """Return the reason for a refusal, or None if the question may pass.

    `count` is how many questions the customer asked in this minute.
    """
    if len(question) > MAX_LENGTH:
        return TOO_LONG
    return TOO_MANY if count > MAX_PER_MINUTE else None
