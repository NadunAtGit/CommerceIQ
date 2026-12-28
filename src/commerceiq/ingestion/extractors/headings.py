"""Find headings by their font, and mark them the way Markdown does."""

import re

MIN_SIZE = 10.5  # smaller bold text is a table title or a note
SECTION_SIZE = 13  # a heading without a number must be at least this big
TITLE_SIZE = 16  # only the document title is this big


def bold_size(line: dict) -> float | None:
    """Return the letter size of a line that is all bold, or None."""
    letters = [char for char in line["chars"] if char["text"].strip()]
    if all("Bold" in char["fontname"] for char in letters):
        return letters[0]["size"]
    return None


def heading_level(text: str, size: float | None) -> int | None:
    """Return 0 for the title, 1 for '2. Fees', 2 for '2.1 Cards', None for text."""
    if size is None or size < MIN_SIZE:
        return None
    if size >= TITLE_SIZE:
        return 0
    if number := re.match(r"\d+(\.\d+)*", text):
        return len(number.group().split("."))
    return 1 if size >= SECTION_SIZE else None


def mark_headings(lines: list[dict]) -> list[str]:
    """Return the text of each line, with '#' marks in front of headings."""
    marked = []
    heading_size = None  # letter size of the line above, if it was a heading
    for line in lines:
        text = line["text"]
        size = bold_size(line)
        level = heading_level(text, size)
        if heading_size and size == heading_size and not text[0].isdigit():
            marked[-1] += f" {text}"  # a long heading that wrapped to a second line
        elif level is not None:
            marked.append(f"{'#' * (level + 1)} {text}")
            heading_size = size
        else:
            marked.append(text)
            heading_size = None
    return marked
