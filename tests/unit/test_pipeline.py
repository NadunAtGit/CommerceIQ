"""Check that every file type ends up in the same shape."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from commerceiq.ingestion.loaders.pdf_loader import DocumentLoadError
from commerceiq.ingestion.models import DocumentMetadata, IngestedDocument
from commerceiq.ingestion.pipeline import (
    ingest_document,
    load_metadata,
    save_document,
)

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"


@pytest.fixture(scope="module")
def metadata():
    """Return the metadata of every document, keyed by document ID."""
    return {item.document_id: item for item in load_metadata(KB_DIR)}


def test_metadata_loads_for_all_documents(metadata):
    assert len(metadata) == 20
    assert metadata["SS-SUP-ESC-001"].access_level == "restricted"


def test_metadata_without_access_level_is_rejected(metadata):
    values = metadata["SS-POL-RET-002"].model_dump()
    del values["access_level"]
    with pytest.raises(ValidationError):
        DocumentMetadata.model_validate(values)


def test_pdf_parts_have_page_numbers_and_tables(metadata):
    document = ingest_document(KB_DIR, metadata["SS-POL-RET-002"])
    assert [part.page_number for part in document.parts] == [1, 2, 3, 4, 5]
    assert any(part.tables for part in document.parts)


@pytest.mark.parametrize("document_id", ["SS-SUP-FAQ-001", "SS-TRB-TRK-001"])
def test_section_parts_have_headings(metadata, document_id):
    document = ingest_document(KB_DIR, metadata[document_id])
    assert all(part.heading_path for part in document.parts)
    assert all(part.page_number is None for part in document.parts)


def test_unsupported_file_type_gives_a_clear_error(metadata):
    changed = metadata["SS-SUP-FAQ-001"].model_copy(update={"filename": "notes.txt"})
    with pytest.raises(DocumentLoadError, match="Unsupported"):
        ingest_document(KB_DIR, changed)


def test_saved_document_can_be_read_back(metadata, tmp_path):
    document = ingest_document(KB_DIR, metadata["SS-SUP-FAQ-001"])
    path = save_document(document, tmp_path)
    saved = IngestedDocument.model_validate_json(path.read_text(encoding="utf-8"))
    assert saved == document
