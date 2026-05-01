"""Qdrant embedded vector database service."""

import logging
from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    SparseVectorParams,
    Modifier,
    PointStruct,
    SparseVector,
    Filter,
    FieldCondition,
    MatchValue,
    FusionQuery,
    Fusion,
    Prefetch,
    SearchParams,
)
from config import settings

logger = logging.getLogger("synapse.vector_db")


class VectorDBService:
    def __init__(self):
        self.client = QdrantClient(path=settings.QDRANT_PATH)
        self.collection_name = settings.QDRANT_COLLECTION
        self._ensure_collection()

    def _ensure_collection(self):
        """Create collection if it doesn't exist."""
        collections = self.client.get_collections().collections
        existing = [c.name for c in collections]

        if self.collection_name not in existing:
            logger.info(f"Creating Qdrant collection: {self.collection_name}")
            self.client.create_collection(
                collection_name=self.collection_name,
                vectors_config={
                    "text-dense": VectorParams(
                        size=settings.TEXT_EMBED_DIM,
                        distance=Distance.COSINE,
                    ),
                    "image-dense": VectorParams(
                        size=settings.CLIP_EMBED_DIM,
                        distance=Distance.COSINE,
                    ),
                    "audio-dense": VectorParams(
                        size=settings.CLAP_EMBED_DIM,
                        distance=Distance.COSINE,
                    ),
                },
                sparse_vectors_config={
                    "text-sparse": SparseVectorParams(
                        modifier=Modifier.IDF,
                    ),
                },
            )
            logger.info("Qdrant collection created with multimodal vector config")
        else:
            logger.info(f"Qdrant collection '{self.collection_name}' already exists")

    def upsert_point(
        self,
        point_id: str,
        payload: dict,
        text_dense: list[float] | None = None,
        image_dense: list[float] | None = None,
        audio_dense: list[float] | None = None,
        text_sparse_indices: list[int] | None = None,
        text_sparse_values: list[float] | None = None,
    ):
        """Upsert a single point with multimodal vectors."""
        vectors = {}
        if text_dense is not None:
            vectors["text-dense"] = text_dense
        if image_dense is not None:
            vectors["image-dense"] = image_dense
        if audio_dense is not None:
            vectors["audio-dense"] = audio_dense

        sparse_vectors = {}
        if text_sparse_indices is not None and text_sparse_values is not None:
            sparse_vectors["text-sparse"] = SparseVector(
                indices=text_sparse_indices,
                values=text_sparse_values,
            )

        # Combine all vectors
        all_vectors = {**vectors}
        if sparse_vectors:
            all_vectors.update(sparse_vectors)

        point = PointStruct(
            id=point_id,
            vector=all_vectors,
            payload=payload,
        )

        self.client.upsert(
            collection_name=self.collection_name,
            points=[point],
        )

    def upsert_batch(self, points: list[PointStruct]):
        """Upsert a batch of points."""
        if points:
            self.client.upsert(
                collection_name=self.collection_name,
                points=points,
            )

    def search_text(self, query_vector: list[float], limit: int = 10, modality_filter: str | None = None):
        """Search using text-dense vectors."""
        search_filter = None
        if modality_filter:
            search_filter = Filter(
                must=[FieldCondition(key="modality", match=MatchValue(value=modality_filter))]
            )

        return self.client.search(
            collection_name=self.collection_name,
            query_vector=("text-dense", query_vector),
            limit=limit,
            query_filter=search_filter,
        )

    def search_image(self, query_vector: list[float], limit: int = 10):
        """Search using image-dense (CLIP) vectors."""
        return self.client.search(
            collection_name=self.collection_name,
            query_vector=("image-dense", query_vector),
            limit=limit,
        )

    def search_audio(self, query_vector: list[float], limit: int = 10):
        """Search using audio-dense (CLAP) vectors."""
        return self.client.search(
            collection_name=self.collection_name,
            query_vector=("audio-dense", query_vector),
            limit=limit,
        )

    def hybrid_search(
        self,
        text_dense: list[float] | None = None,
        image_dense: list[float] | None = None,
        audio_dense: list[float] | None = None,
        sparse_indices: list[int] | None = None,
        sparse_values: list[float] | None = None,
        limit: int = 10,
    ):
        """Hybrid search with Reciprocal Rank Fusion across modalities."""
        prefetches = []

        if text_dense is not None:
            prefetches.append(
                Prefetch(
                    query=text_dense,
                    using="text-dense",
                    limit=limit * 2,
                )
            )

        if image_dense is not None:
            prefetches.append(
                Prefetch(
                    query=image_dense,
                    using="image-dense",
                    limit=limit * 2,
                )
            )

        if audio_dense is not None:
            prefetches.append(
                Prefetch(
                    query=audio_dense,
                    using="audio-dense",
                    limit=limit * 2,
                )
            )

        if sparse_indices is not None and sparse_values is not None:
            prefetches.append(
                Prefetch(
                    query=SparseVector(indices=sparse_indices, values=sparse_values),
                    using="text-sparse",
                    limit=limit * 2,
                )
            )

        if not prefetches:
            return []

        results = self.client.query_points(
            collection_name=self.collection_name,
            prefetch=prefetches,
            query=FusionQuery(fusion=Fusion.RRF),
            limit=limit,
        )

        return results.points

    def delete_by_file_path(self, file_path: str):
        """Delete all points associated with a file path."""
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="file_path", match=MatchValue(value=file_path))]
            ),
        )

    def delete_by_folder_id(self, folder_id: int):
        """Delete all points associated with a folder."""
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=Filter(
                must=[FieldCondition(key="folder_id", match=MatchValue(value=folder_id))]
            ),
        )

    def get_collection_info(self):
        """Get collection statistics."""
        try:
            info = self.client.get_collection(self.collection_name)
            return {
                "points_count": info.points_count,
                "vectors_count": info.vectors_count,
                "status": str(info.status),
            }
        except Exception:
            return {"points_count": 0, "vectors_count": 0, "status": "unknown"}
