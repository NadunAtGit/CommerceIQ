"""Load Word documents as a list of sections."""

import re
from pathlib import Path

import docx
from docx.opc.exceptions import PackageNotFoundError
from docx.table import Table
from docx.text.paragraph import Paragraph

from commerceiq.ingestion.loaders.pdf_loader import DocumentLoadError
from commerceiq.ingestion.loaders.sections import SectionBuilder, SectionText


def visible_text(paragraph: Paragraph) -> str:
    """Return the text a reader can see, leaving out Word's hidden text."""
    runs = []
    for item in paragraph.iter_inner_content():
        runs.extend(getattr(item, "runs", [item]))  # a hyperlink holds several runs
    return "".join(run.text for run in runs if not run.font.hidden).strip()


def cell_text(cell) -> str:
    return " ".join(visible_text(paragraph) for paragraph in cell.paragraphs).strip()


def add_paragraph(builder: SectionBuilder, paragraph: Paragraph) -> None:
    text = visible_text(paragraph)
    style = paragraph.style.name
    heading = re.fullmatch(r"Heading (\d)", style)

    if style == "Title":
        builder.add_heading(0, text)
    elif heading:
        builder.add_heading(int(heading.group(1)), text)
    elif style.startswith("List Bullet") and text:
        builder.add_line(f"• {text}")
    else:
        builder.add_line(text)


def add_table(builder: SectionBuilder, table: Table) -> None:
    rows = [[cell_text(cell) for cell in row.cells] for row in table.rows]
    if len(rows) == 1:
        builder.add_line(" ".join(rows[0]))  # a warning box, not a real table
    else:
        builder.add_table(rows)


def load_docx(path: Path, document_id: str) -> list[SectionText]:
    """Return the sections of a Word document in reading order."""
    if not path.is_file():
        raise FileNotFoundError(f"DOCX not found: {path}")
    try:
        document = docx.Document(str(path))
    except PackageNotFoundError as error:
        raise DocumentLoadError(f"Cannot read DOCX: {path}") from error

    builder = SectionBuilder(document_id, path.name)
    for block in document.iter_inner_content():
        if isinstance(block, Table):
            add_table(builder, block)
        else:
            add_paragraph(builder, block)
    return builder.finish()
