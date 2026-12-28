"""See how close sentences are in meaning."""

from commerceiq.embeddings.embedder import Embedder
from commerceiq.retrieval.similarity import top_matches

QUESTION = "My phone won't turn on"
SENTENCES = [
    "The device does not switch on.",
    "Turn left on the main road.",
    "The refund goes to your card.",
    "It is sunny today.",
]


def main() -> None:
    embedder = Embedder()
    vectors = embedder.embed_documents(SENTENCES)
    print(f"Each sentence is now {vectors.shape[1]} numbers, such as:")
    print(vectors[0][:5].round(3), "\n")

    print(QUESTION)
    query_vector = embedder.embed_query(QUESTION)
    for row, score in top_matches(query_vector, vectors, limit=len(SENTENCES)):
        print(f"  {score:.2f}  {SENTENCES[row]}")


if __name__ == "__main__":
    main()
