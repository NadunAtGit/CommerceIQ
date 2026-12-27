"""Ask questions and see which chunks are closest in meaning."""

from pathlib import Path

from commerceiq.embeddings.embedder import Embedder
from commerceiq.ingestion.models import SearchChunk
from commerceiq.retrieval.similarity import top_matches

CHUNKS_PATH = Path(__file__).resolve().parents[1] / "data/processed/chunks.jsonl"


def load_chunks() -> list[SearchChunk]:
    if not CHUNKS_PATH.is_file():
        raise SystemExit("No chunks found. Run scripts/chunk.py first.")
    lines = CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
    return [SearchChunk.model_validate_json(line) for line in lines]


def main() -> None:
    chunks = load_chunks()
    embedder = Embedder()
    print(f"Reading {len(chunks)} chunks...")
    vectors = embedder.embed_documents([chunk.search_text for chunk in chunks])

    while question := input("\nQuestion (press Enter to stop): ").strip():
        query_vector = embedder.embed_query(question)
        for row, score in top_matches(query_vector, vectors, limit=5):
            chunk = chunks[row]
            context = chunk.search_text.splitlines()[0]
            level = chunk.metadata.access_level
            print(f"  {score:.2f}  [{level}] {chunk.chunk_id}  {context}")


if __name__ == "__main__":
    main()
