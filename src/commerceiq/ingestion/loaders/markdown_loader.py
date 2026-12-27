"""Load Markdown documents as a list of sections."""

import re
from pathlib import Path

from commerceiq.ingestion.loaders.sections import SectionBuilder, SectionText

FRONT_MATTER = re.compile(r"\A---\n.*?\n---\n", re.DOTALL)
COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
HEADING = re.compile(r"(#{1,6}) (.+)")
BULLET = re.compile(r"\s*[-*] (.+)")
DIVIDER_ROW = re.compile(r"[|\s:-]+")


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def load_markdown(path: Path, document_id: str) -> list[SectionText]:
    """Return the sections of a Markdown document in reading order."""
    if not path.is_file():
        raise FileNotFoundError(f"Markdown not found: {path}")

    text = path.read_text(encoding="utf-8")
    text = COMMENT.sub("", FRONT_MATTER.sub("", text))
    builder = SectionBuilder(document_id, path.name)
    table_rows: list[list[str]] = []

    for line in [*text.splitlines(), ""]:
        if line.startswith("|"):
            if not DIVIDER_ROW.fullmatch(line):
                table_rows.append(split_row(line))
            continue
        if table_rows:
            builder.add_table(table_rows)
            table_rows = []

        line = re.sub(r"\*\*(.+?)\*\*", r"\1", line)  # remove bold marks
        if heading := HEADING.fullmatch(line):
            builder.add_heading(len(heading.group(1)) - 1, heading.group(2))
        elif bullet := BULLET.fullmatch(line):
            builder.add_line(f"• {bullet.group(1)}")
        else:
            builder.add_line(line)
    return builder.finish()
