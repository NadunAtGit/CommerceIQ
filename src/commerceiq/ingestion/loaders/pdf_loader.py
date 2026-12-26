"""Extract text from PDF files, one page at a time."""

from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException


class DocumentLoadError(Exception):
    """Raised when a document exists but cannot be read."""


@dataclass(frozen=True)
class PageText:
    """The text of one page, with enough detail to cite it later."""

    document_id: str
    source: str
    page_number: int
    text: str

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()


def load_pdf(path: Path, document_id: str) -> list[PageText]:
    """Return one PageText per page. Page numbers start at 1."""
    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    try:
        with pdfplumber.open(path) as pdf:
            return [
                PageText(
                    document_id=document_id,
                    source=path.name,
                    page_number=number,
                    text=page.extract_text(),
                )
                for number, page in enumerate(pdf.pages, start=1)
            ]
    except PdfminerException as error:
        raise DocumentLoadError(f"Cannot read PDF: {path}") from error
