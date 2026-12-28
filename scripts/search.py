"""Ask questions as a customer, an agent or a senior agent."""

import argparse

from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.embeddings.embedder import Embedder
from commerceiq.security.access import ROLE_ACCESS
from commerceiq.vector_store.chunk_store import ChunkStore


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=ROLE_ACCESS, default="customer")
    parser.add_argument("--include-expired", action="store_true")
    parser.add_argument("--method", choices=["vector", "words"], default="vector")
    options = parser.parse_args()

    store = ChunkStore(QdrantClient(url=Settings().qdrant_url))
    embedder = Embedder()
    print(f"You are searching as: {options.role}, by {options.method}")

    while question := input("\nQuestion (press Enter to stop): ").strip():
        if options.method == "words":
            search, query = store.search_words, question
        else:
            search, query = store.search, embedder.embed_query(question)
        results = search(
            query, role=options.role, include_expired=options.include_expired
        )
        for chunk, score in results:
            context = chunk.search_text.splitlines()[0]
            level = chunk.metadata.access_level
            print(f"  {score:.2f}  [{level}] {chunk.chunk_id}  {context}")


if __name__ == "__main__":
    main()
