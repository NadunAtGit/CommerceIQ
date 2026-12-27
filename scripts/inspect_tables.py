"""Print the tables found in a PDF, one readable line per row."""

import sys
from pathlib import Path

from commerceiq.ingestion.table_processing.table_extractor import extract_tables


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/inspect_tables.py <path-to-pdf>")

    for table in extract_tables(Path(sys.argv[1]), document_id="INSPECT"):
        print(f"\n===== Page {table.page_number}: {table.title or '[no title]'} =====")
        for line in table.rows_as_text():
            print(line)


if __name__ == "__main__":
    main()
