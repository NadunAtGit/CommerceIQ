"""Check that table rows keep their column names, zones and page numbers."""

from pathlib import Path

import pytest

from commerceiq.evaluation.extraction_metrics import row_recall
from commerceiq.ingestion.table_processing.table_extractor import (
    extract_tables,
    fill_merged_cells,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DOCS_DIR = PROJECT_ROOT / "data" / "knowledge_base" / "documents"


@pytest.fixture(scope="module")
def rate_tables():
    path = DOCS_DIR / "logistics" / "shipping_rates_and_zones.pdf"
    return extract_tables(path, "SS-LOG-RAT-001")


@pytest.fixture(scope="module")
def electronics_tables():
    path = DOCS_DIR / "products" / "electronics_catalogue.pdf"
    return extract_tables(path, "SS-PRD-ELC-001")


def test_merged_cells_are_filled_but_empty_cells_stay_empty():
    rows = [["Dehiwala", "Z1", ""], ["Nugegoda", None, ""], ["Kandy", "Z3", "x"]]
    assert fill_merged_cells(rows) == [
        ["Dehiwala", "Z1", ""],
        ["Nugegoda", "Z1", ""],
        ["Kandy", "Z3", "x"],
    ]


def test_every_town_has_a_zone(rate_tables):
    towns = [table for table in rate_tables if "Locality directory" in table.title]
    rows = [row for table in towns for row in table.rows]
    zone = towns[0].header.index("Zone")
    assert len(rows) == 68
    assert all(row[zone].startswith("Z") for row in rows)


def test_long_table_keeps_its_title_and_page_numbers(rate_tables):
    towns = [table for table in rate_tables if "Locality directory" in table.title]
    assert [table.page_number for table in towns] == [4, 5, 6]


def test_row_text_contains_column_names(rate_tables):
    lines = [line for table in rate_tables for line in table.rows_as_text()]
    assert (
        "Locality: Dehiwala; District: Colombo; Zone: Z1 Colombo Metro; "
        "Standard days: 1-2; Express: Yes; Same-day: Yes"
    ) in lines


def test_drawings_are_skipped_and_split_headers_are_fixed(electronics_tables):
    assert all(table.title for table in electronics_tables)
    index = next(t for t in electronics_tables if "master index" in t.title)
    assert "Warranty (months)" in index.header


def test_row_recall_needs_every_cell():
    expected = [["Dehiwala", "Z1"], ["Nugegoda", "Z1"]]
    assert row_recall([["Dehiwala", "Z1"], ["Nugegoda", ""]], expected) == 0.5
