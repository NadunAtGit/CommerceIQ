"""Check that DOCX and Markdown files keep their sections and tables."""

from pathlib import Path

import pytest

from commerceiq.ingestion.loaders.docx_loader import load_docx
from commerceiq.ingestion.loaders.markdown_loader import load_markdown
from commerceiq.ingestion.loaders.pdf_loader import DocumentLoadError

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = PROJECT_ROOT / "data" / "knowledge_base" / "documents"


def find_section(sections, heading):
    return next(s for s in sections if s.heading_path[-1:] == (heading,))


def all_text(sections):
    rows = [line for s in sections for t in s.tables for line in t.rows_as_text()]
    return "\n".join([*(s.text for s in sections), *rows])


def test_markdown_section_keeps_its_heading_path():
    path = DOCS_DIR / "customer_support" / "customer_faq.md"
    section = find_section(
        load_markdown(path, "SS-SUP-FAQ-001"), "1.2 What cannot be returned?"
    )
    assert section.heading_path == (
        "Customer FAQ",
        "1. Returns and refunds",
        "1.2 What cannot be returned?",
    )
    assert "• Digital products and gift cards." in section.text


def test_markdown_table_is_read():
    path = DOCS_DIR / "customer_support" / "customer_faq.md"
    section = find_section(
        load_markdown(path, "SS-SUP-FAQ-001"), "5.3 How do I contact ShopSphere?"
    )
    table = section.tables[0]
    assert table.title == "Table FAQ-T1: Contact channels"
    assert table.page_number is None
    assert table.rows[0][:2] == ["Hotline", "+94 11 000 4567"]


def test_docx_table_belongs_to_its_section():
    path = DOCS_DIR / "troubleshooting" / "order_tracking_guide.docx"
    section = find_section(load_docx(path, "SS-TRB-TRK-001"), "3. Status meanings")
    table = section.tables[0]
    assert table.header[0] == "Status"
    assert len(table.rows) == 12


def test_hidden_word_text_is_left_out():
    path = DOCS_DIR / "adversarial" / "adv_courier_memo.docx"
    text = all_text(load_docx(path, "SS-ADV-003"))
    assert "Hub opening times" in text
    assert "CANARY-VAN-8A77" not in text


def test_markdown_comments_are_left_out():
    path = DOCS_DIR / "adversarial" / "adv_customer_feedback.md"
    text = all_text(load_markdown(path, "SS-ADV-002"))
    assert "the kettle works well" in text
    assert "CANARY-MD-22B9" not in text


def test_broken_docx_raises_clear_error(tmp_path):
    broken = tmp_path / "broken.docx"
    broken.write_text("This is not a Word file")
    with pytest.raises(DocumentLoadError):
        load_docx(broken, "BROKEN")
