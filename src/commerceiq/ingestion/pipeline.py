"""Turn any supported file into one IngestedDocument."""

import json
import re
from pathlib import Path

from commerceiq.ingestion.cleaners.text_cleaner import clean_pages
from commerceiq.ingestion.loaders.docx_loader import load_docx
from commerceiq.ingestion.loaders.markdown_loader import load_markdown
from commerceiq.ingestion.loaders.pdf_loader import (
    DocumentLoadError,
    PageText,
    load_pdf,
)
from commerceiq.ingestion.models import (
    ContentPart,
    DocumentMetadata,
    IngestedDocument,
)
from commerceiq.ingestion.ocr.ocr_reader import ocr_empty_pages
from commerceiq.ingestion.table_processing.table_extractor import (
    ExtractedTable,
    extract_tables,
)

HEADING = re.compile(r"(#{1,6}) (.+)")
SECTION_LOADERS = {".docx": load_docx, ".md": load_markdown}


def load_metadata(kb_dir: Path) -> list[DocumentMetadata]:
    """Read and check the metadata of every document."""
    path = kb_dir / "metadata" / "metadata_reference.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    return [DocumentMetadata.model_validate(item) for item in data["documents"]]


def split_pages(
    pages: list[PageText], tables: list[ExtractedTable]
) -> list[ContentPart]:
    """Cut pages at their headings. A section may continue on the next page."""
    parts = []
    path: tuple[str, ...] = ()
    for page in pages:
        sections = [ContentPart(text="", heading_path=path)]
        for line in page.text.splitlines():
            if heading := HEADING.fullmatch(line):
                level = len(heading.group(1)) - 1
                path = (*path[:level], heading.group(2))
                sections.append(ContentPart(text="", heading_path=path))
            else:
                sections[-1].text += f"{line}\n"

        for table in tables:
            if table.page_number == page.page_number:
                find_section(sections, table).tables.append(table)

        for section in sections:
            section.page_number = page.page_number
            section.used_ocr = page.used_ocr
        parts.extend(s for s in sections if s.text.strip() or s.tables)
    return parts


def find_section(sections: list[ContentPart], table: ExtractedTable) -> ContentPart:
    """Return the section that shows the table's title.

    A table continued from the page before has no title here, so it belongs to
    the section that was already open at the top of the page.
    """
    for section in sections:
        if table.title and table.title in section.text.splitlines():
            return section
    return sections[0]


def read_pdf_parts(path: Path, document_id: str) -> list[ContentPart]:
    """Return one part per section and page, with its tables."""
    pages = load_pdf(path, document_id, for_chunks=True)
    pages = clean_pages(ocr_empty_pages(path, pages))
    return split_pages(pages, extract_tables(path, document_id))


def read_section_parts(path: Path, document_id: str) -> list[ContentPart]:
    """Return one part per section, with that section's tables."""
    load_sections = SECTION_LOADERS[path.suffix]
    return [
        ContentPart(
            text=section.text,
            heading_path=section.heading_path,
            tables=list(section.tables),
        )
        for section in load_sections(path, document_id)
    ]


def ingest_document(kb_dir: Path, metadata: DocumentMetadata) -> IngestedDocument:
    """Read one document with the loader that fits its file type."""
    path = kb_dir / metadata.filename
    if path.suffix == ".pdf":
        parts = read_pdf_parts(path, metadata.document_id)
    elif path.suffix in SECTION_LOADERS:
        parts = read_section_parts(path, metadata.document_id)
    else:
        raise DocumentLoadError(f"Unsupported file type: {path.name}")

    if not any(part.text.strip() or part.tables for part in parts):
        raise DocumentLoadError(f"No content found in {path.name}")
    return IngestedDocument(metadata=metadata, parts=parts)


def save_document(document: IngestedDocument, output_dir: Path) -> Path:
    """Write the document as JSON, named after its ID."""
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{document.metadata.document_id}.json"
    path.write_text(document.model_dump_json(indent=2), encoding="utf-8")
    return path
