"""Score the DOCX and Markdown loaders against the expected text and tables."""

import csv
import json
from pathlib import Path

from commerceiq.evaluation.extraction_metrics import (
    phrase_recall,
    row_recall,
    word_scores,
)
from commerceiq.ingestion.loaders.docx_loader import load_docx
from commerceiq.ingestion.loaders.markdown_loader import load_markdown
from commerceiq.ingestion.loaders.sections import SectionText

KB_DIR = Path(__file__).resolve().parents[1] / "data" / "knowledge_base"
LOADERS = {".docx": load_docx, ".md": load_markdown}


def as_plain_text(sections: list[SectionText]) -> str:
    """Join everything the loader found, so it can be compared as one text."""
    parts = []
    previous = ()
    for section in sections:
        path = section.heading_path
        new_headings = [
            heading
            for i, heading in enumerate(path)
            if path[: i + 1] != previous[: i + 1]
        ]
        previous = path
        parts += [*new_headings, section.text]
        for table in section.tables:
            rows = [table.header, *table.rows]
            parts += [table.title, *(" ".join(row) for row in rows)]
    return "\n".join(parts)


def main() -> None:
    registry_path = KB_DIR / "metadata" / "document_registry.csv"
    with registry_path.open(encoding="utf-8", newline="") as file:
        records = list(csv.DictReader(file))

    print(f"{'Document':<28}{'Precision':>11}{'Recall':>9}{'Phrases':>9}{'Rows':>8}")
    for record in records:
        path = KB_DIR / record["filename"]
        if path.suffix not in LOADERS or record["status"] == "test":
            continue

        sections = LOADERS[path.suffix](path, record["document_id"])
        text = as_plain_text(sections)
        rows = [r for s in sections for table in s.tables for r in table.rows]

        truth_dir = KB_DIR / "ground_truth" / path.stem
        expected = (truth_dir / "text.txt").read_text(encoding="utf-8")
        tables = json.loads((truth_dir / "tables.json").read_text(encoding="utf-8"))
        expected_rows = [row for table in tables for row in table["rows"]]

        precision, recall = word_scores(text, expected)
        phrases = phrase_recall(text, expected)
        correct = row_recall(rows, expected_rows)
        print(
            f"{path.stem:<28}{precision:>11.1%}{recall:>9.1%}"
            f"{phrases:>9.1%}{correct:>8.1%}"
        )


if __name__ == "__main__":
    main()
