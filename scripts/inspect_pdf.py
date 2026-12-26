"""Print the text extracted from a PDF, so a person can judge its quality."""

import sys
from pathlib import Path

from commerceiq.ingestion.loaders.pdf_loader import load_pdf


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit("Usage: python scripts/inspect_pdf.py <path-to-pdf>")

    for page in load_pdf(Path(sys.argv[1]), document_id="INSPECT"):
        print(f"\n===== Page {page.page_number}: {len(page.text)} characters =====")
        print(page.text if not page.is_empty else "[no text found]")


if __name__ == "__main__":
    main()
