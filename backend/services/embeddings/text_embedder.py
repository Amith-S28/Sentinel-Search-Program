"""Text embedding using Sentence Transformers (100% local, CPU)."""

import logging
import numpy as np
from sentence_transformers import SentenceTransformer
from config import settings

logger = logging.getLogger("synapse.text_embedder")


class TextEmbedder:
    def __init__(self):
        logger.info(f"Loading text model: {settings.TEXT_EMBED_MODEL}")
        self.model = SentenceTransformer(
            settings.TEXT_EMBED_MODEL,
            device="cpu",
        )
        self.dimension = settings.TEXT_EMBED_DIM
        logger.info(f"Text model loaded ({self.dimension}-dim)")

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of text strings."""
        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True,
            batch_size=32,
            show_progress_bar=False,
        )
        return embeddings.tolist()
