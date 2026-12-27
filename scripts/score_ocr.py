"""Score OCR on the scanned pages, with and without the confidence filter."""

import json
import re
from collections import Counter
from pathlib import Path

from commerceiq.evaluation.extraction_metrics import phrase_recall, word_scores
from commerceiq.ingestion.cleaners.text_cleaner import fix_bullets
from commerceiq.ingestion.loaders.pdf_loader import load_pdf
from commerceiq.ingestion.ocr.ocr_reader import MIN_CONFIDENCE, ocr_empty_pages

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"


def missing_numbers(extracted: str, expected: str) -> list[str]:
    """Return the numbers that are missing, counting repeats."""
    pattern = r"\d+(?:[.,]\d+)*"
    found = Counter(re.findall(pattern, extracted))
    wanted = Counter(re.findall(pattern, expected))
    return sorted((wanted - found).elements())


def main() -> None:
    for path in sorted((KB_DIR / "documents" / "scanned_ocr").glob("*.pdf")):
        truth_path = KB_DIR / "ground_truth" / "scanned_ocr" / path.stem / "pages.json"
        truth = json.loads(truth_path.read_text(encoding="utf-8"))
        empty_pages = load_pdf(path, "OCR-SCORE")

        for min_confidence in (0, MIN_CONFIDENCE):
            print(f"\n{path.stem}, confidence >= {min_confidence}")
            pages = ocr_empty_pages(path, empty_pages, min_confidence)
            for page, answer in zip(pages, truth, strict=True):
                expected = fix_bullets(answer["expected_text"])
                precision, recall = word_scores(page.text, expected)
                phrases = phrase_recall(page.text, expected)
                print(
                    f"  page {page.page_number}: precision {precision:.1%}, "
                    f"recall {recall:.1%}, phrases {phrases:.1%}, "
                    f"missing numbers {missing_numbers(page.text, expected)}"
                )


if __name__ == "__main__":
    main()
