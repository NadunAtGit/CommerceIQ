"""The shared shape that every document has after ingestion."""

from datetime import date

from pydantic import BaseModel

from commerceiq.ingestion.table_processing.table_extractor import ExtractedTable


class DocumentMetadata(BaseModel):
    """The facts about a document that search and citations will need."""

    document_id: str
    document_name: str
    document_type: str
    category: str
    version: str
    status: str
    effective_from: date
    effective_until: date | None
    access_level: str
    filename: str
    include_in_production_index: bool


class ContentPart(BaseModel):
    """One page of a PDF, or one section of a Word or Markdown file."""

    text: str
    page_number: int | None = None
    heading_path: tuple[str, ...] = ()
    used_ocr: bool = False
    tables: list[ExtractedTable] = []


class IngestedDocument(BaseModel):
    metadata: DocumentMetadata
    parts: list[ContentPart]


class Chunk(BaseModel):
    """A small piece of a document: the unit we search for and cite."""

    chunk_id: str
    document_id: str
    text: str
    page_number: int | None = None
    heading_path: tuple[str, ...] = ()
    is_table: bool = False


class SearchChunk(Chunk):
    """A chunk with everything that search, filters and citations need."""

    search_text: str
    token_count: int
    metadata: DocumentMetadata
