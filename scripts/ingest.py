"""Read every document in the knowledge base and save it as JSON."""

import sys
from pathlib import Path

from commerceiq.ingestion.loaders.pdf_loader import DocumentLoadError
from commerceiq.ingestion.ocr.ocr_reader import OcrError
from commerceiq.ingestion.pipeline import (
    ingest_document,
    load_metadata,
    save_document,
)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
KB_DIR = DATA_DIR / "knowledge_base"
OUTPUT_DIR = DATA_DIR / "processed" / "documents"


def main() -> None:
    failed = []
    print(f"{'Document':<20}{'Parts':>7}{'Tables':>8}{'Words':>8}{'OCR':>5}  Access")
    for metadata in load_metadata(KB_DIR):
        try:
            document = ingest_document(KB_DIR, metadata)
        except (DocumentLoadError, OcrError, FileNotFoundError) as error:
            failed.append(metadata.document_id)
            print(f"{metadata.document_id:<20}  FAILED: {error}")
            continue

        save_document(document, OUTPUT_DIR)
        parts = document.parts
        tables = sum(len(part.tables) for part in parts)
        words = sum(len(part.text.split()) for part in parts)
        ocr = sum(part.used_ocr for part in parts)
        print(
            f"{metadata.document_id:<20}{len(parts):>7}{tables:>8}{words:>8}{ocr:>5}"
            f"  {metadata.access_level}"
        )

    if failed:
        sys.exit(f"\n{len(failed)} document(s) failed: {', '.join(failed)}")
    print(f"\nAll documents saved in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
