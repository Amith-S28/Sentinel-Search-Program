"""Retrieval service — hybrid search + query fusion across modalities."""

import logging
from database import execute_query

logger = logging.getLogger("synapse.retrieval")


class RetrievalService:
    def __init__(self, vector_db, text_embedder=None, image_embedder=None, audio_embedder=None, sparse_embedder=None):
        self.vector_db = vector_db
        self.text_embedder = text_embedder
        self.image_embedder = image_embedder
        self.audio_embedder = audio_embedder
        self.sparse_embedder = sparse_embedder

    def search(
        self,
        text_query: str | None = None,
        image_path: str | None = None,
        audio_path: str | None = None,
        top_k: int = 10,
    ) -> list[dict]:
        """Perform multimodal hybrid search.

        Embeds the query in all relevant spaces and fuses results using RRF.
        """
        text_dense = None
        image_dense = None
        audio_dense = None
        sparse_indices = None
        sparse_values = None

        # ─── Embed text query ──────────────────────────────────
        if text_query and self.text_embedder:
            # Text-dense embedding
            text_dense = self.text_embedder.embed_text(text_query)

            # Sparse embedding for keyword matching
            if self.sparse_embedder:
                sparse_indices, sparse_values = self.sparse_embedder.embed_sparse(text_query)

            # Also embed in CLIP space for image search
            if self.image_embedder:
                image_dense = self.image_embedder.embed_text_for_image_search(text_query)

            # Also embed in CLAP space for audio search
            if self.audio_embedder:
                audio_dense = self.audio_embedder.embed_text_for_audio_search(text_query)

        # ─── Embed image query ─────────────────────────────────
        if image_path and self.image_embedder:
            image_dense = self.image_embedder.embed_image(image_path)

        # ─── Embed audio query ─────────────────────────────────
        if audio_path and self.audio_embedder:
            result = self.audio_embedder.process_audio(audio_path)
            audio_dense = result["embedding"]
            # Also use the transcript for text search
            if result["transcript"] and self.text_embedder:
                text_dense = self.text_embedder.embed_text(result["transcript"])
                if self.sparse_embedder:
                    sparse_indices, sparse_values = self.sparse_embedder.embed_sparse(result["transcript"])

        # ─── Perform hybrid search ─────────────────────────────
        results = self.vector_db.hybrid_search(
            text_dense=text_dense,
            image_dense=image_dense,
            audio_dense=audio_dense,
            sparse_indices=sparse_indices,
            sparse_values=sparse_values,
            limit=top_k,
        )

        # ─── Format results ───────────────────────────────────
        formatted = []
        seen_files = set()

        for point in results:
            payload = point.payload
            file_path = payload.get("file_path", "")

            formatted.append({
                "document_id": payload.get("document_id"),
                "file_path": file_path,
                "file_name": payload.get("file_name", ""),
                "modality": payload.get("modality", ""),
                "chunk_text": payload.get("chunk_text", ""),
                "page_number": payload.get("page_number"),
                "score": point.score if hasattr(point, "score") else 0.0,
            })

        logger.info(f"Search returned {len(formatted)} results")
        return formatted
