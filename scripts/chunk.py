"""Turn the ingested documents into search-ready chunks."""

from collections import Counter
from pathlib import Path
from statistics import median

from commerceiq.ingestion.chunking.search_ready import (
    load_token_counter,
    make_search_chunks,
)
from commerceiq.ingestion.models import IngestedDocument, SearchChunk

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


def save_chunks(chunks: list[SearchChunk], path: Path) -> None:
    """Write one chunk per line."""
    lines = [chunk.model_dump_json() for chunk in chunks]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    tokens = [chunk.token_count for chunk in chunks]
    levels = Counter(chunk.metadata.access_level for chunk in chunks)
    print(f"{path.name}: {len(chunks)} chunks {dict(levels)}")
    print(f"  tokens: middle {median(tokens):.0f}, largest {max(tokens)}")


def main() -> None:
    paths = sorted((PROCESSED_DIR / "documents").glob("*.json"))
    if not paths:
        raise SystemExit("No documents found. Run scripts/ingest.py first.")

    count_tokens = load_token_counter()
    production, test_only = [], []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        document = IngestedDocument.model_validate_json(text)
        is_production = document.metadata.include_in_production_index
        target = production if is_production else test_only
        target.extend(make_search_chunks(document, count_tokens))

    save_chunks(production, PROCESSED_DIR / "chunks.jsonl")
    save_chunks(test_only, PROCESSED_DIR / "chunks_test_only.jsonl")


if __name__ == "__main__":
    main()
