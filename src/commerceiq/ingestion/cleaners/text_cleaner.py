"""Remove extraction noise from pages without touching their real content."""

import re
from collections import Counter
from dataclasses import replace

from commerceiq.ingestion.loaders.pdf_loader import PageText

EDGE_LINES = 3
MIN_PAGES = 3
MIN_SHARE = 0.8


def fix_bullets(text: str) -> str:
    """Replace the unreadable bullet symbol with a real bullet."""
    return text.replace("(cid:127)", "•")


def _pattern(line: str) -> str:
    """Hide the digits, so 'Page 1 of 5' and 'Page 2 of 5' look the same."""
    return re.sub(r"\d+", "#", line.strip())


def _edge_positions(lines: list[str]) -> set[int]:
    """Return the positions of the first and last few lines."""
    count = len(lines)
    return {i for i in range(count) if i < EDGE_LINES or i >= count - EDGE_LINES}


def find_repeated_lines(pages: list[PageText]) -> set[str]:
    """Find line patterns at the page edges that appear on most pages."""
    if len(pages) < MIN_PAGES:
        return set()

    pages_seen = Counter()
    for page in pages:
        lines = page.text.splitlines()
        pages_seen.update({_pattern(lines[i]) for i in _edge_positions(lines)})

    needed = MIN_SHARE * len(pages)
    return {pattern for pattern, seen in pages_seen.items() if seen >= needed}


def clean_pages(pages: list[PageText]) -> list[PageText]:
    """Return cleaned copies of the pages. The originals stay unchanged."""
    repeated = find_repeated_lines(pages)
    cleaned = []
    for page in pages:
        lines = page.text.splitlines()
        edges = _edge_positions(lines)
        kept = [
            line
            for i, line in enumerate(lines)
            if not (i in edges and _pattern(line) in repeated)
        ]
        cleaned.append(replace(page, text=fix_bullets("\n".join(kept))))
    return cleaned
