"""Embed every chunk and store it in Qdrant."""

from pathlib import Path

from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.embeddings.embedder import Embedder
from commerceiq.ingestion.models import SearchChunk
from commerceiq.vector_store.chunk_store import ChunkStore

CHUNKS_PATH = Path(__file__).resolve().parents[1] / "data/processed/chunks.jsonl"


def main() -> None:
    if not CHUNKS_PATH.is_file():
        raise SystemExit("No chunks found. Run scripts/chunk.py first.")
    lines = CHUNKS_PATH.read_text(encoding="utf-8").splitlines()
    chunks = [SearchChunk.model_validate_json(line) for line in lines]

    print(f"Embedding {len(chunks)} chunks...")
    vectors = Embedder().embed_documents([chunk.search_text for chunk in chunks])
    count = ChunkStore(QdrantClient(url=Settings().qdrant_url)).rebuild(chunks, vectors)
    print(f"Qdrant now holds {count} chunks.")


if __name__ == "__main__":
    main()
