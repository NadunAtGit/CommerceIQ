"""Shared building blocks for documents that have sections instead of pages."""

from dataclasses import dataclass

from commerceiq.ingestion.table_processing.table_extractor import ExtractedTable


@dataclass(frozen=True)
class SectionText:
    """The content under one heading, with enough detail to cite it later."""

    document_id: str
    source: str
    heading_path: tuple[str, ...]
    text: str
    tables: tuple[ExtractedTable, ...]


class SectionBuilder:
    """Collect headings, lines and tables in order, then return the sections."""

    def __init__(self, document_id: str, source: str) -> None:
        self.document_id = document_id
        self.source = source
        self._sections: list[SectionText] = []
        self._path: tuple[str, ...] = ()
        self._lines: list[str] = []
        self._tables: list[ExtractedTable] = []

    def add_heading(self, level: int, text: str) -> None:
        """Start a new section. Level 0 is the document title."""
        self._close_section()
        self._path = (*self._path[:level], text)

    def add_line(self, text: str) -> None:
        if text.strip():
            self._lines.append(text)

    def add_table(self, rows: list[list[str]]) -> None:
        """Add a table, using the line above it as its title if it is a caption."""
        has_caption = bool(self._lines) and self._lines[-1].startswith("Table ")
        title = self._lines.pop() if has_caption else ""
        header, *body = rows
        self._tables.append(
            ExtractedTable(self.document_id, self.source, None, title, header, body)
        )

    def finish(self) -> list[SectionText]:
        self._close_section()
        return self._sections

    def _close_section(self) -> None:
        if self._lines or self._tables:
            self._sections.append(
                SectionText(
                    document_id=self.document_id,
                    source=self.source,
                    heading_path=self._path,
                    text="\n".join(self._lines),
                    tables=tuple(self._tables),
                )
            )
        self._lines, self._tables = [], []
