"""Store chunks in Qdrant, and search only those the reader may see."""

from uuid import NAMESPACE_URL, uuid5

import numpy as np
from qdrant_client import QdrantClient, models

from commerceiq.ingestion.models import SearchChunk
from commerceiq.security.access import allowed_levels

COLLECTION = "shopsphere_chunks"
FILTER_FIELDS = ["metadata.access_level", "metadata.status"]


def is_one_of(field: str, values: list[str]) -> models.FieldCondition:
    return models.FieldCondition(key=field, match=models.MatchAny(any=values))


class ChunkStore:
    """Save and search chunks in one Qdrant collection."""

    def __init__(self, client: QdrantClient) -> None:
        self._client = client

    def rebuild(self, chunks: list[SearchChunk], vectors: np.ndarray) -> int:
        """Replace everything in the collection, and return the new count."""
        if self._client.collection_exists(COLLECTION):
            self._client.delete_collection(COLLECTION)
        self._client.create_collection(
            COLLECTION,
            vectors_config=models.VectorParams(
                size=vectors.shape[1], distance=models.Distance.COSINE
            ),
        )
        for field in FILTER_FIELDS:
            self._client.create_payload_index(
                COLLECTION, field, models.PayloadSchemaType.KEYWORD
            )

        points = [
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, chunk.chunk_id)),
                vector=vector.tolist(),
                payload=chunk.model_dump(mode="json"),
            )
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        self._client.upload_points(COLLECTION, points, wait=True)
        return self._client.count(COLLECTION).count

    def search(
        self,
        query_vector: np.ndarray,
        role: str,
        limit: int = 5,
        include_expired: bool = False,
    ) -> list[tuple[SearchChunk, float]]:
        """Return the closest chunks that this role may read, best first."""
        statuses = ["active", "expired"] if include_expired else ["active"]
        result = self._client.query_points(
            COLLECTION,
            query=query_vector.tolist(),
            query_filter=models.Filter(
                must=[
                    is_one_of("metadata.access_level", allowed_levels(role)),
                    is_one_of("metadata.status", statuses),
                ]
            ),
            limit=limit,
        )
        return [
            (SearchChunk.model_validate(point.payload), point.score)
            for point in result.points
        ]
