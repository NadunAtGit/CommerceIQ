"""Ask questions as a customer, an agent or a senior agent."""

import argparse

from qdrant_client import QdrantClient

from commerceiq.config.settings import Settings
from commerceiq.embeddings.embedder import Embedder
from commerceiq.retrieval.reranker import Reranker
from commerceiq.retrieval.retriever import METHODS, Retriever
from commerceiq.security.access import ROLE_ACCESS
from commerceiq.vector_store.chunk_store import ChunkStore


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--role", choices=ROLE_ACCESS, default="customer")
    parser.add_argument("--include-expired", action="store_true")
    parser.add_argument("--method", choices=METHODS, default="hybrid")
    parser.add_argument("--rerank", action="store_true")
    options = parser.parse_args()

    store = ChunkStore(QdrantClient(url=Settings().qdrant_url))
    reranker = Reranker() if options.rerank else None
    retriever = Retriever(store, Embedder(), options.method, reranker)
    print(f"You are searching as: {options.role}, by {options.method}")

    while question := input("\nQuestion (press Enter to stop): ").strip():
        results = retriever.find(
            question, options.role, include_expired=options.include_expired
        )
        for chunk, score in results:
            context = chunk.search_text.splitlines()[0]
            level = chunk.metadata.access_level
            print(f"  {score:.2f}  [{level}] {chunk.chunk_id}  {context}")


if __name__ == "__main__":
    main()
