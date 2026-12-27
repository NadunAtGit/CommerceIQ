"""Compare plain and layout-aware PDF text with the expected text."""

import csv
from pathlib import Path

from commerceiq.evaluation.extraction_metrics import phrase_recall, word_scores
from commerceiq.ingestion.cleaners.text_cleaner import clean_pages
from commerceiq.ingestion.loaders.pdf_loader import load_pdf

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"


def extract(path: Path, document_id: str, fix_layout: bool) -> str:
    pages = clean_pages(load_pdf(path, document_id, fix_layout=fix_layout))
    return "\n".join(page.text for page in pages)


def main() -> None:
    registry_path = KB_DIR / "metadata" / "document_registry.csv"
    with registry_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    print(f"{'Document':<32}{'Precision':>11}{'Recall':>9}{'Phrase recall':>19}")
    for row in rows:
        path = KB_DIR / row["filename"]
        if path.suffix != ".pdf" or row["status"] == "test":
            continue

        expected_path = KB_DIR / "ground_truth" / path.stem / "text.txt"
        expected = expected_path.read_text(encoding="utf-8")
        plain = extract(path, row["document_id"], fix_layout=False)
        fixed = extract(path, row["document_id"], fix_layout=True)

        precision, recall = word_scores(fixed, expected)
        before = phrase_recall(plain, expected)
        after = phrase_recall(fixed, expected)
        phrases = f"{before:.1%} -> {after:.1%}"
        print(f"{path.stem:<32}{precision:>11.1%}{recall:>9.1%}{phrases:>19}")


if __name__ == "__main__":
    main()
