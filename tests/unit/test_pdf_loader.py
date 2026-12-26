"""Check PDF extraction against real ShopSphere documents."""

from pathlib import Path

import pytest

from commerceiq.ingestion.loaders.pdf_loader import DocumentLoadError, load_pdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = PROJECT_ROOT / "data" / "knowledge_base" / "documents"
RETURN_POLICY = DOCS_DIR / "policies" / "return_refund_policy_v2.pdf"
SCANNED_POLICY = DOCS_DIR / "scanned_ocr" / "scanned_return_policy_pages.pdf"


def test_pages_are_numbered_from_one():
    pages = load_pdf(RETURN_POLICY, "SS-POL-RET-002")
    assert [page.page_number for page in pages] == [1, 2, 3, 4, 5]


def test_page_keeps_its_source():
    first_page = load_pdf(RETURN_POLICY, "SS-POL-RET-002")[0]
    assert first_page.document_id == "SS-POL-RET-002"
    assert first_page.source == "return_refund_policy_v2.pdf"
    assert "within 30 calendar days" in first_page.text


def test_scanned_pdf_has_empty_pages():
    pages = load_pdf(SCANNED_POLICY, "SS-OCR-001")
    assert len(pages) == 2
    assert all(page.is_empty for page in pages)


def test_missing_file_raises_error():
    with pytest.raises(FileNotFoundError):
        load_pdf(DOCS_DIR / "does_not_exist.pdf", "NONE")


def test_broken_pdf_raises_clear_error(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_text("This is not a PDF")
    with pytest.raises(DocumentLoadError):
        load_pdf(broken, "BROKEN")
