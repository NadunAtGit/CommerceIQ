"""Check that pages are read in the order a person would read them."""

from pathlib import Path

import pytest

from commerceiq.evaluation.extraction_metrics import phrase_recall
from commerceiq.ingestion.loaders.pdf_loader import load_pdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = PROJECT_ROOT / "data" / "knowledge_base" / "documents"
WARRANTY = DOCS_DIR / "policies" / "warranty_policy.pdf"
RETURN_POLICY = DOCS_DIR / "policies" / "return_refund_policy_v2.pdf"
LEGACY_POLICY = DOCS_DIR / "legacy" / "legacy_return_policy_v1.pdf"


def test_left_column_is_read_before_right_column():
    text = load_pdf(WARRANTY, "SS-POL-WAR-001")[0].text
    assert "2. Coverage principles\n2.1 What is covered" in text
    assert text.index("2.3 Display pixels") < text.index("Televisions and laptops")


def test_no_text_is_lost_or_repeated():
    plain = load_pdf(WARRANTY, "SS-POL-WAR-001", fix_layout=False)
    fixed = load_pdf(WARRANTY, "SS-POL-WAR-001")
    for before, after in zip(plain, fixed, strict=True):
        assert sorted(before.text.split()) == sorted(after.text.split())


def test_single_column_document_is_unchanged():
    plain = load_pdf(RETURN_POLICY, "SS-POL-RET-002", fix_layout=False)
    assert load_pdf(RETURN_POLICY, "SS-POL-RET-002") == plain


def test_watermark_letters_are_removed():
    text = load_pdf(LEGACY_POLICY, "SS-POL-RET-001")[0].text
    assert "WARNING: Expired document" in text


def test_phrase_recall_notices_word_order():
    expected = "return the item within thirty days"
    assert phrase_recall(expected, expected) == pytest.approx(1.0)
    assert phrase_recall("days thirty within item the return", expected) == 0.0


def test_tables_can_be_left_out():
    text = load_pdf(WARRANTY, "SS-POL-WAR-001", for_chunks=True)[1].text
    assert "5.1 Electronics" in text
    assert "SS-EL-101" not in text
