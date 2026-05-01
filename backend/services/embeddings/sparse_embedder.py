"""BM25-style sparse vector generation using TF-IDF."""

import logging
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import json
import os
from config import settings

logger = logging.getLogger("synapse.sparse_embedder")

VOCAB_PATH = str(settings.DATA_DIR / "tfidf_vocab.json")


class SparseEmbedder:
    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            max_features=30000,
            sublinear_tf=True,
            strip_accents="unicode",
            stop_words="english",
        )
        self._is_fitted = False
        self._load_vocab()

    def _load_vocab(self):
        """Load saved vocabulary if it exists."""
        if os.path.exists(VOCAB_PATH):
            try:
                with open(VOCAB_PATH, "r") as f:
                    vocab = json.load(f)
                self.vectorizer.vocabulary_ = vocab
                self.vectorizer._tfidf._idf_diag = None  # Will be re-fitted
                self._is_fitted = False
                logger.info(f"Loaded TF-IDF vocabulary ({len(vocab)} terms)")
            except Exception as e:
                logger.warning(f"Failed to load vocabulary: {e}")

    def _save_vocab(self):
        """Save vocabulary to disk."""
        if hasattr(self.vectorizer, "vocabulary_"):
            try:
                # Convert numpy int64 to native int for JSON serialization
                vocab = {k: int(v) for k, v in self.vectorizer.vocabulary_.items()}
                with open(VOCAB_PATH, "w") as f:
                    json.dump(vocab, f)
            except Exception as e:
                logger.warning(f"Failed to save vocabulary: {e}")

    def fit(self, texts: list[str]):
        """Fit the vectorizer on a corpus of texts."""
        if texts:
            self.vectorizer.fit(texts)
            self._is_fitted = True
            self._save_vocab()
            logger.info(f"TF-IDF fitted on {len(texts)} documents")

    def embed_sparse(self, text: str) -> tuple[list[int], list[float]]:
        """Generate sparse vector for a text string.

        Returns (indices, values) tuple compatible with Qdrant SparseVector.
        """
        if not self._is_fitted:
            # If not fitted yet, fit on this text alone as a bootstrap
            self.vectorizer.fit([text])
            self._is_fitted = True

        tfidf_vector = self.vectorizer.transform([text])
        coo = tfidf_vector.tocoo()

        indices = coo.col.tolist()
        values = coo.data.tolist()

        return indices, values

    def embed_sparse_batch(self, texts: list[str]) -> list[tuple[list[int], list[float]]]:
        """Generate sparse vectors for a batch of texts."""
        if not self._is_fitted:
            self.vectorizer.fit(texts)
            self._is_fitted = True
            self._save_vocab()

        results = []
        for text in texts:
            indices, values = self.embed_sparse(text)
            results.append((indices, values))
        return results
