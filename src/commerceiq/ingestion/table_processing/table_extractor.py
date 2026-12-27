"""Extract PDF tables so that every row keeps its meaning."""

from dataclasses import dataclass
from pathlib import Path

from pdfplumber.page import Page

from commerceiq.ingestion.extractors.page_layout import remove_watermark
from commerceiq.ingestion.loaders.pdf_loader import open_pdf

CAPTION_GAP = 30  # a caption sits at most this far above its table

# Narrow columns split these words across lines, and no rule can rejoin them safely.
HEADER_FIXES = {
    "Warran ty (mon ths)": "Warranty (months)",
    "Weigh t (kg)": "Weight (kg)",
}


@dataclass(frozen=True)
class ExtractedTable:
    """One table, or the part of a long table that sits on one page."""

    document_id: str
    source: str
    page_number: int | None  # None for documents without pages
    title: str
    header: list[str]
    rows: list[list[str]]

    def rows_as_text(self) -> list[str]:
        """Write each row as 'Column: value; Column: value'."""
        return [
            "; ".join(
                f"{name}: {value}" for name, value in zip(self.header, row, strict=True)
            )
            for row in self.rows
        ]


def clean_cell(cell: str | None) -> str:
    """Join wrapped lines and remove extra spaces."""
    return " ".join((cell or "").split())


def clean_header(cell: str | None) -> str:
    text = clean_cell(cell)
    return HEADER_FIXES.get(text, text)


def fill_merged_cells(rows: list[list[str | None]]) -> list[list[str | None]]:
    """Copy a merged cell's value into every row it covers.

    pdfplumber returns None for a cell hidden by a merge, and "" for an empty cell.
    """
    filled = []
    for row in rows:
        above = filled[-1] if filled else row
        filled.append(
            [above[i] if cell is None else cell for i, cell in enumerate(row)]
        )
    return filled


def find_caption(page: Page, table_top: float) -> str:
    """Return the 'Table ...' line just above a table, or an empty string."""
    for line in reversed(page.extract_text_lines()):
        is_close = table_top - CAPTION_GAP <= line["top"] < table_top
        if is_close and line["text"].startswith("Table "):
            return line["text"]
    return ""


def extract_tables(
    path: Path, document_id: str, fill_merged: bool = True
) -> list[ExtractedTable]:
    """Return every table in a PDF.

    Set fill_merged to False to see the gaps that merged cells leave.
    """
    tables = []
    with open_pdf(path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            page = remove_watermark(page)
            for found in page.find_tables():
                cells = found.extract()
                header, *body = fill_merged_cells(cells) if fill_merged else cells
                if not body:
                    continue  # a drawing, not a table

                header = [clean_header(cell) for cell in header]
                title = find_caption(page, found.bbox[1])
                if not title and tables and tables[-1].header == header:
                    title = tables[-1].title  # continued from the previous page

                tables.append(
                    ExtractedTable(
                        document_id=document_id,
                        source=path.name,
                        page_number=number,
                        title=title,
                        header=header,
                        rows=[[clean_cell(cell) for cell in row] for row in body],
                    )
                )
    return tables
