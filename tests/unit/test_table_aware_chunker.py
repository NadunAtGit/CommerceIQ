"""Check that tables are cut between rows, never inside one."""

from pathlib import Path

import pytest

from commerceiq.ingestion.chunking.table_aware import (
    chunk_table_aware,
    split_table,
    text_without_titles,
)
from commerceiq.ingestion.models import ContentPart
from commerceiq.ingestion.pipeline import ingest_document, load_metadata
from commerceiq.ingestion.table_processing.table_extractor import ExtractedTable

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge_base"


@pytest.fixture
def fees():
    """Return a table where every row is 4 words long as text."""
    return ExtractedTable(
        document_id="DOC-1",
        source="fees.pdf",
        page_number=1,
        title="Table 1: Fees",
        header=["Zone", "Fee"],
        rows=[["Z1", "300"], ["Z2", "400"], ["Z3", "500"]],
    )


def test_rows_stay_whole_and_every_piece_has_the_title(fees):
    assert split_table(fees, size=8) == [
        "Table 1: Fees\nZone: Z1; Fee: 300\nZone: Z2; Fee: 400",
        "Table 1: Fees\nZone: Z3; Fee: 500",
    ]


def test_a_row_longer_than_the_size_is_not_cut(fees):
    assert len(split_table(fees, size=1)) == 3


def test_table_title_is_not_repeated_in_the_text(fees):
    part = ContentPart(text="Our fees\nTable 1: Fees\nPay on time", tables=[fees])
    assert text_without_titles(part) == "Our fees\nPay on time"


def test_a_word_table_reaches_the_chunks():
    metadata = {item.document_id: item for item in load_metadata(KB_DIR)}
    document = ingest_document(KB_DIR, metadata["SS-SUP-FAQ-001"])
    chunks = chunk_table_aware(document)
    assert any(c.is_table and "+94 11 000 4567" in c.text for c in chunks)
    assert len({chunk.chunk_id for chunk in chunks}) == len(chunks)
