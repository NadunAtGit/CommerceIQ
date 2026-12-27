"""Compare extracted table rows with the expected rows."""

import csv
import json
from pathlib import Path

from commerceiq.evaluation.extraction_metrics import row_recall
from commerceiq.ingestion.table_processing.table_extractor import extract_tables

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"


def extract_rows(path: Path, document_id: str, fill_merged: bool) -> list[list[str]]:
    tables = extract_tables(path, document_id, fill_merged=fill_merged)
    return [row for table in tables for row in table.rows]


def main() -> None:
    registry_path = KB_DIR / "metadata" / "document_registry.csv"
    with registry_path.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))

    print(f"{'Document':<32}{'Rows':>6}{'Correct rows':>20}")
    for record in records:
        path = KB_DIR / record["filename"]
        if path.suffix != ".pdf" or record["status"] == "test":
            continue

        expected_path = KB_DIR / "ground_truth" / path.stem / "tables.json"
        expected_tables = json.loads(expected_path.read_text(encoding="utf-8"))
        expected = [row for table in expected_tables for row in table["rows"]]

        gaps = extract_rows(path, record["document_id"], fill_merged=False)
        filled = extract_rows(path, record["document_id"], fill_merged=True)
        before = row_recall(gaps, expected)
        after = row_recall(filled, expected)
        change = f"{before:.1%} -> {after:.1%}"
        print(f"{path.stem:<32}{len(expected):>6}{change:>20}")


if __name__ == "__main__":
    main()
