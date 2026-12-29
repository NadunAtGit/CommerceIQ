"""Find dates in an answer that appear nowhere in the evidence."""

import re

MONTHS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]
_MONTH = rf"(?P<month>{'|'.join(MONTHS)})[a-z]*\.?"
_DAY = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
PATTERNS = [
    re.compile(r"\b(?P<year>\d{4})-(?P<month>\d{2})-(?P<day>\d{2})\b"),  # 2026-12-30
    re.compile(rf"\b{_DAY} (?:of )?{_MONTH}(?:,? (?P<year>\d{{4}}))?\b"),  # 30 December
    re.compile(rf"\b{_MONTH} {_DAY}\b(?:,? (?P<year>\d{{4}}))?"),  # December 30, 2026
]
HYPHENS = str.maketrans("\u2010\u2011\u2012\u2013", "----")

Day = tuple[int, int, int | None]  # month, day, and the year if it was written


def find_dates(text: str) -> dict[Day, str]:
    """Return each date in the text, with the words that were used for it."""
    dates = {}
    for pattern in PATTERNS:
        for match in pattern.finditer(text.translate(HYPHENS)):
            month, year = match["month"], match["year"]
            number = int(month) if month.isdigit() else MONTHS.index(month) + 1
            day = (number, int(match["day"]), int(year) if year else None)
            dates[day] = match[0]
    return dates


def invented_dates(answer: str, evidence: str) -> list[str]:
    """Return the dates of the answer that the evidence does not contain."""
    known = find_dates(evidence)
    known_without_year = {(month, day) for month, day, _ in known}
    return [
        words
        for (month, day, year), words in find_dates(answer).items()
        if (month, day) not in known_without_year
        or (year and not {(month, day, year), (month, day, None)} & known.keys())
    ]
