"""Check that PDF headings are found, joined and used as sections."""

from pathlib import Path

import pytest

from commerceiq.ingestion.extractors.headings import heading_level, mark_headings
from commerceiq.ingestion.loaders.pdf_loader import PageText
from commerceiq.ingestion.pipeline import (
    ingest_document,
    load_metadata,
    split_pages,
)
from commerceiq.ingestion.table_processing.table_extractor import ExtractedTable

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"


def make_line(text: str, size: float, font: str = "Sans-Bold") -> dict:
    """Build a line the way pdfplumber describes it."""
    chars = [{"text": letter, "size": size, "fontname": font} for letter in text]
    return {"text": text, "chars": chars}


@pytest.mark.parametrize(
    ("text", "size", "level"),
    [
        ("Return Policy", 19.6, 0),
        ("2. Eligibility", 13.8, 1),
        ("2.1 General conditions", 11.2, 2),
        ("WARNING: Expired document", 10.8, None),
        ("Table 1: Fees", 9.0, None),
    ],
)
def test_heading_level(text, size, level):
    assert heading_level(text, size) == level


def test_long_heading_is_joined_and_normal_text_is_unmarked():
    lines = [
        make_line("7.1 Failed payment with money", 11),
        make_line("deducted", 11),
        make_line("7 days is normal.", 11, font="Sans"),
    ]
    assert mark_headings(lines) == [
        "### 7.1 Failed payment with money deducted",
        "7 days is normal.",
    ]


def test_section_and_table_continue_on_the_next_page():
    pages = [
        PageText("DOC-1", "a.pdf", 1, "# Rates\n## 1. Zones\nTable 1: Zones"),
        PageText("DOC-1", "a.pdf", 2, "More zones\n## 2. Fees\nPay on time"),
    ]
    tables = [
        ExtractedTable("DOC-1", "a.pdf", page, "Table 1: Zones", ["Zone"], [["Z1"]])
        for page in (1, 2)
    ]
    parts = split_pages(pages, tables)
    assert [(part.page_number, part.heading_path) for part in parts] == [
        (1, ("Rates", "1. Zones")),
        (2, ("Rates", "1. Zones")),
        (2, ("Rates", "2. Fees")),
    ]
    assert [len(part.tables) for part in parts] == [1, 1, 0]


def test_real_pdf_sections():
    metadata = {item.document_id: item for item in load_metadata(KB_DIR)}
    document = ingest_document(KB_DIR, metadata["SS-POL-WAR-001"])
    headings = [part.heading_path[-1] for part in document.parts]
    assert "2.3 Display pixels" in headings
    assert "5.2 Home appliances" in headings
