"""Check that scanned pages are read, and normal pages are left alone."""

import shutil
from pathlib import Path

import pytest

from commerceiq.config.settings import Settings
from commerceiq.ingestion.loaders.pdf_loader import load_pdf
from commerceiq.ingestion.ocr.ocr_reader import (
    OcrError,
    keep_word,
    ocr_empty_pages,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = PROJECT_ROOT / "data" / "knowledge_base" / "documents"
SCANNED_RATES = DOCS_DIR / "scanned_ocr" / "scanned_shipping_rates_page.pdf"
RETURN_POLICY = DOCS_DIR / "policies" / "return_refund_policy_v2.pdf"

needs_tesseract = pytest.mark.skipif(
    shutil.which(Settings().tesseract_cmd) is None, reason="Tesseract is not installed"
)


def test_unsure_words_are_dropped_but_numbers_are_kept():
    assert keep_word("Zone", 90, min_confidence=30)
    assert not keep_word("eee", 10, min_confidence=30)
    assert keep_word("1,500", 10, min_confidence=30)
    assert not keep_word(" ", 95, min_confidence=30)


@needs_tesseract
def test_scanned_page_is_read():
    page = ocr_empty_pages(SCANNED_RATES, load_pdf(SCANNED_RATES, "SS-OCR-002"))[0]
    assert page.used_ocr
    assert page.page_number == 1
    assert "Find the delivery zone" in page.text


def test_pages_with_text_are_left_alone():
    pages = load_pdf(RETURN_POLICY, "SS-POL-RET-002")
    assert ocr_empty_pages(RETURN_POLICY, pages) == pages


def test_missing_tesseract_gives_a_clear_error(monkeypatch):
    monkeypatch.setenv("TESSERACT_CMD", "no-such-program")
    with pytest.raises(OcrError):
        ocr_empty_pages(SCANNED_RATES, load_pdf(SCANNED_RATES, "SS-OCR-002"))
