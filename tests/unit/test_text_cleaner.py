"""Check that cleaning removes noise and keeps real content."""

from pathlib import Path

import pytest

from commerceiq.evaluation.extraction_metrics import word_scores
from commerceiq.ingestion.cleaners.text_cleaner import clean_pages
from commerceiq.ingestion.loaders.pdf_loader import PageText, load_pdf

PROJECT_ROOT = Path(__file__).resolve().parents[2]
POLICIES_DIR = PROJECT_ROOT / "data" / "knowledge_base" / "documents" / "policies"


def make_pages(*texts):
    return [PageText("DOC", "doc.pdf", n, text) for n, text in enumerate(texts, 1)]


def test_removes_lines_repeated_at_page_edges():
    pages = make_pages(
        "My Policy\nAlpha\nPage 1 of 3",
        "My Policy\nBravo\nPage 2 of 3",
        "My Policy\nCharlie\nPage 3 of 3",
    )
    assert [page.text for page in clean_pages(pages)] == ["Alpha", "Bravo", "Charlie"]


def test_keeps_repeated_lines_in_the_middle_of_a_page():
    body = "a{0}x\nb{0}x\nc{0}x\nNOTE: Before you buy\nd{0}x\ne{0}x\nf{0}x"
    pages = make_pages(*(body.format(letter) for letter in "pqr"))
    assert all("NOTE: Before you buy" in page.text for page in clean_pages(pages))


def test_short_documents_keep_every_line():
    pages = make_pages("Same line", "Same line")
    assert clean_pages(pages) == pages


def test_bullets_are_readable_and_page_numbers_survive():
    cleaned = clean_pages(make_pages("(cid:127) Unopened items"))
    assert cleaned[0].text == "• Unopened items"
    assert cleaned[0].page_number == 1


def test_real_policy_loses_its_footer_but_keeps_its_rule():
    pages = load_pdf(POLICIES_DIR / "return_refund_policy_v2.pdf", "SS-POL-RET-002")
    text = "\n".join(page.text for page in clean_pages(pages))
    assert "Page 1 of 5" not in text
    assert "(cid:127)" not in text
    assert "within 30 calendar days" in text


def test_word_scores():
    precision, recall = word_scores("the cat sat page", "the cat sat down there")
    assert precision == pytest.approx(3 / 4)
    assert recall == pytest.approx(3 / 5)
