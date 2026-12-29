"""Store chunks in Qdrant, and search only those the reader may see."""

from uuid import NAMESPACE_URL, uuid5

import numpy as np
from qdrant_client import QdrantClient, models

from commerceiq.ingestion.models import SearchChunk
from commerceiq.security.access import allowed_levels

COLLECTION = "shopsphere_chunks"
FILTER_FIELDS = ["metadata.access_level", "metadata.status"]
TEXT_FIELD = "search_text"
CANDIDATES = 20  # how many chunks each search gives to the combined one

Results = list[tuple[SearchChunk, float]]


def is_one_of(field: str, values: list[str]) -> models.FieldCondition:
    return models.FieldCondition(key=field, match=models.MatchAny(any=values))


def reader_filter(role: str, include_expired: bool) -> models.Filter:
    """Allow only the chunks that this role may read."""
    statuses = ["active", "expired"] if include_expired else ["active"]
    return models.Filter(
        must=[
            is_one_of("metadata.access_level", allowed_levels(role)),
            is_one_of("metadata.status", statuses),
        ]
    )


def to_results(response: models.QueryResponse) -> Results:
    return [
        (SearchChunk.model_validate(point.payload), point.score)
        for point in response.points
    ]


class ChunkStore:
    """Save and search chunks in one Qdrant collection."""

    def __init__(self, client: QdrantClient, collection: str = COLLECTION) -> None:
        self._client = client
        self._collection = collection

    def rebuild(self, chunks: list[SearchChunk], vectors: np.ndarray) -> int:
        """Replace everything in the collection, and return the new count."""
        if self._client.collection_exists(self._collection):
            self._client.delete_collection(self._collection)
        self._client.create_collection(
            self._collection,
            vectors_config=models.VectorParams(
                size=vectors.shape[1], distance=models.Distance.COSINE
            ),
        )
        for field in FILTER_FIELDS:
            self._client.create_payload_index(
                self._collection, field, models.PayloadSchemaType.KEYWORD
            )
        self._client.create_payload_index(
            self._collection,
            TEXT_FIELD,
            models.TextIndexParams(
                type=models.TextIndexType.TEXT,
                stopwords=models.Language.ENGLISH,  # skip words like "the"
                stemmer=models.SnowballParams(  # treat "returns" as "return"
                    type=models.Snowball.SNOWBALL,
                    language=models.SnowballLanguage.ENGLISH,
                ),
                scoring=True,  # rank with BM25
            ),
        )

        points = [
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, chunk.chunk_id)),
                vector=vector.tolist(),
                payload=chunk.model_dump(mode="json"),
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        self._client.upload_points(self._collection, points, wait=True)
        return self._client.count(self._collection).count

    def search(
        self,
        query_vector: np.ndarray,
        role: str,
        limit: int = 5,
        include_expired: bool = False,
    ) -> Results:
        """Return the chunks with the closest meaning, best first."""
        result = self._client.query_points(
            self._collection,
            query=query_vector.tolist(),
            query_filter=reader_filter(role, include_expired),
            limit=limit,
        )
        return to_results(result)

    def search_words(
        self,
        question: str,
        role: str,
        limit: int = 5,
        include_expired: bool = False,
    ) -> Results:
        """Return the chunks that share the most useful words, best first."""
        result = self._client.query_points(
            self._collection,
            query=models.TextQuery(text=question),
            using=TEXT_FIELD,
            query_filter=reader_filter(role, include_expired),
            limit=limit,
        )
        return to_results(result)

    def search_hybrid(
        self,
        question: str,
        query_vector: np.ndarray,
        role: str,
        limit: int = 5,
        include_expired: bool = False,
    ) -> Results:
        """Run both searches, and combine their places in the two lists."""
        allowed = reader_filter(role, include_expired)
        by_meaning = models.Prefetch(
            query=query_vector.tolist(), filter=allowed, limit=CANDIDATES
        )
        by_words = models.Prefetch(
            query=models.TextQuery(text=question),
            using=TEXT_FIELD,
            filter=allowed,
            limit=CANDIDATES,
        )
        result = self._client.query_points(
            self._collection,
            prefetch=[by_meaning, by_words],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            limit=limit,
        )
        return to_results(result)
