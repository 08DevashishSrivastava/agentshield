"""CPU-optimized Sentence Transformers embedding service (all-MiniLM-L6-v2)."""

from __future__ import annotations

import logging
import threading
from typing import List, Optional, Sequence

import numpy as np

from fastapi_backend.config import Settings
from fastapi_backend.security.redaction import redact_text

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Lazy-loads sentence-transformers/all-MiniLM-L6-v2 on CPU with secret redaction."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None
        self._lock = threading.Lock()

    def _load_model(self):
        with self._lock:
            if self._model is None:
                from sentence_transformers import SentenceTransformer

                logger.info(
                    "Loading embedding model '%s' on device '%s'",
                    self.settings.embedding_model,
                    self.settings.embedding_device,
                )
                self._model = SentenceTransformer(
                    self.settings.embedding_model,
                    device=self.settings.embedding_device,
                )
        return self._model

    @property
    def model_name(self) -> str:
        return self.settings.embedding_model

    @property
    def dimension(self) -> int:
        return self.settings.embedding_dimension

    def embed_texts(self, texts: Sequence[str]) -> List[List[float]]:
        if not texts:
            return []
        sanitized = [redact_text(t or "").strip()[:1500] or "empty" for t in texts]
        model = self._load_model()
        vectors = model.encode(
            sanitized,
            batch_size=self.settings.embedding_batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return [[float(x) for x in row] for row in np.asarray(vectors, dtype=np.float32)]

    def embed_query(self, query: str) -> List[float]:
        return self.embed_texts([query])[0]

    @staticmethod
    def cosine_similarity_matrix(query_vec: Sequence[float], doc_vecs: Sequence[Sequence[float]]) -> List[float]:
        if not doc_vecs:
            return []
        q = np.asarray(query_vec, dtype=np.float32)
        d = np.asarray(doc_vecs, dtype=np.float32)
        q_norm = np.linalg.norm(q) or 1.0
        d_norms = np.linalg.norm(d, axis=1)
        d_norms = np.where(d_norms == 0, 1.0, d_norms)
        sims = (d @ q) / (d_norms * q_norm)
        return [float(s) for s in sims]
