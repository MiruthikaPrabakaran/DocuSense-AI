"""PyTorch-backed SentenceTransformer embedding wrapper for RAG."""

from __future__ import annotations

from functools import lru_cache
from typing import Protocol

import numpy as np
import torch

DEFAULT_EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


class EmbedderProtocol(Protocol):
    """Minimal embedder interface allowing lightweight test doubles."""

    dimension: int

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        ...


@lru_cache(maxsize=2)
def _load_sentence_transformer(model_name: str):
    from sentence_transformers import SentenceTransformer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    return SentenceTransformer(model_name, device=device)


class SentenceTransformerEmbedder:
    """Generates L2-normalized PyTorch-backed embeddings."""

    def __init__(self, model_name: str = DEFAULT_EMBEDDING_MODEL) -> None:
        self.model_name = model_name
        self._model = _load_sentence_transformer(model_name)
        dim_fn = getattr(
            self._model,
            "get_embedding_dimension",
            self._model.get_sentence_embedding_dimension,
        )
        self.dimension = int(dim_fn())

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """Encode texts into L2-normalized float32 vectors of shape (N, D)."""
        if not texts:
            return np.zeros((0, self.dimension), dtype=np.float32)

        with torch.no_grad():
            vectors = self._model.encode(
                texts,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
        return np.asarray(vectors, dtype=np.float32)
