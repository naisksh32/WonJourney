# SBERT/타 임베딩 모델 로딩 및 추상화. 배치 임베딩 함수, 캐시/디바이스 설정 담당
from __future__ import annotations

import logging
import threading
from typing import List, Sequence

import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError as exc:  # pragma: no cover - defensive guard
    SentenceTransformer = None  # type: ignore
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None

from .config import get_settings

logger = logging.getLogger(__name__)

_MODEL_LOCK = threading.Lock()
_MODEL: SentenceTransformer | None = None


class EmbeddingError(RuntimeError):
    """Raised when the embedding model is unavailable."""


def _ensure_backend() -> None:
    if SentenceTransformer is None:
        raise EmbeddingError(
            "sentence-transformers is not installed"
        ) from _IMPORT_ERROR


def _load_model() -> SentenceTransformer:
    settings = get_settings()

    if _MODEL is not None:
        return _MODEL

    with _MODEL_LOCK:
        if _MODEL is not None:
            return _MODEL

        _ensure_backend()
        model = SentenceTransformer(settings.embedding_model)
        model.max_seq_length = getattr(model, "max_seq_length", 512)
        logger.info(
            "Loaded embedding model %s on device %s",
            settings.embedding_model,
            model.device,
        )
        globals()["_MODEL"] = model
        return model


def get_embedding_model() -> SentenceTransformer:
    """Return the shared SentenceTransformer instance."""

    return _load_model()


def embed_texts(
    texts: Sequence[str],
    *,
    normalize: bool = True,
    batch_size: int = 32,
) -> List[List[float]]:
    """Compute embeddings for a batch of texts."""

    if not texts:
        return []

    model = _load_model()
    embeddings = model.encode(
        list(texts),
        batch_size=batch_size,
        show_progress_bar=False,
        normalize_embeddings=normalize,
        convert_to_numpy=True,
    )

    if not normalize:
        embeddings = _l2_normalize(embeddings)

    return embeddings.astype(np.float32).tolist()


def embed_query(text: str) -> List[float]:
    """Embed a single query string."""

    if not text:
        raise ValueError("query text must not be empty")

    return embed_texts([text])[0]


def _l2_normalize(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms


__all__ = [
    "EmbeddingError",
    "get_embedding_model",
    "embed_texts",
    "embed_query",
]