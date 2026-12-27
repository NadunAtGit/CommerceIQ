"""Compare raw and cleaned PDF text with the expected text."""

import csv
from pathlib import Path

from commerceiq.evaluation.extraction_metrics import word_scores
from commerceiq.ingestion.cleaners.text_cleaner import clean_pages
from commerceiq.ingestion.loaders.pdf_loader import PageText, load_pdf

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"


def join_text(pages: list[PageText]) -> str:
    return "\n".join(page.text for page in pages)


def main() -> None:
    registry_path = KB_DIR / "metadata" / "document_registry.csv"
    with registry_path.open(encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))

    print(f"{'Document':<32}{'Precision':>18}{'Recall':>18}")
    for row in rows:
        path = KB_DIR / row["filename"]
        if path.suffix != ".pdf" or row["status"] == "test":
            continue

        expected_path = KB_DIR / "ground_truth" / path.stem / "text.txt"
        expected = expected_path.read_text(encoding="utf-8")
        raw = load_pdf(path, row["document_id"])
        raw_p, raw_r = word_scores(join_text(raw), expected)
        new_p, new_r = word_scores(join_text(clean_pages(raw)), expected)
        precision = f"{raw_p:.1%} -> {new_p:.1%}"
        recall = f"{raw_r:.1%} -> {new_r:.1%}"
        print(f"{path.stem:<32}{precision:>18}{recall:>18}")


if __name__ == "__main__":
    main()
