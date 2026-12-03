"""Single local FAISS index with strict pre-search ID scoping and atomic sync."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import threading

import faiss
import numpy as np


@dataclass(frozen=True)
class VectorHit:
    """Single FAISS similarity match keyed by PostgreSQL/SQLite `document_chunks.id`."""

    chunk_id: int
    score: float


class FaissVectorStore:
    """Thread-safe local FAISS IndexIDMap2(IndexFlatIP) store."""

    def __init__(self, index_path: Path, dimension: int = 384) -> None:
        self.index_path = index_path
        self.dimension = dimension
        self._lock = threading.RLock()
        self._index = self._load_or_create()

    def _load_or_create(self) -> faiss.IndexIDMap2:
        if self.index_path.exists():
            loaded = faiss.read_index(str(self.index_path))
            if loaded.d != self.dimension:
                raise ValueError(
                    f"FAISS index dimension {loaded.d} != expected {self.dimension}."
                )
            return loaded
        return faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))

    def _save_atomic(self) -> None:
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self.index_path.with_suffix(".faiss.tmp")
        faiss.write_index(self._index, str(tmp_path))
        tmp_path.replace(self.index_path)

    @property
    def total_vectors(self) -> int:
        with self._lock:
            return int(self._index.ntotal)

    def add_vectors(self, chunk_ids: list[int], vectors: np.ndarray) -> None:
        """Insert vectors keyed by DB chunk IDs and persist atomically."""
        if not chunk_ids:
            return
        ids_arr = np.asarray(chunk_ids, dtype=np.int64)
        vecs_arr = np.asarray(vectors, dtype=np.float32)
        if vecs_arr.ndim != 2 or vecs_arr.shape != (len(chunk_ids), self.dimension):
            raise ValueError("Vector matrix shape mismatch for FAISS insertion.")

        with self._lock:
            self._index.add_with_ids(vecs_arr, ids_arr)
            self._save_atomic()

    def remove_vectors(self, chunk_ids: list[int]) -> int:
        """Delete vectors for removed/updated documents and persist atomically."""
        if not chunk_ids:
            return 0
        ids_arr = np.asarray(chunk_ids, dtype=np.int64)
        with self._lock:
            if self._index.ntotal == 0:
                return 0
            removed = int(self._index.remove_ids(ids_arr))
            if removed > 0:
                self._save_atomic()
            return removed

    def rebuild(self, chunk_ids: list[int], vectors: np.ndarray) -> None:
        """Rebuild the entire FAISS index cleanly from DB source-of-truth rows."""
        with self._lock:
            fresh = faiss.IndexIDMap2(faiss.IndexFlatIP(self.dimension))
            if chunk_ids:
                ids_arr = np.asarray(chunk_ids, dtype=np.int64)
                vecs_arr = np.asarray(vectors, dtype=np.float32)
                fresh.add_with_ids(vecs_arr, ids_arr)
            self._index = fresh
            self._save_atomic()

    def search_scoped(
        self,
        query_vector: np.ndarray,
        *,
        allowed_chunk_ids: list[int],
        top_k: int = 4,
    ) -> list[VectorHit]:
        """Search ONLY within `allowed_chunk_ids` so other users' vectors never rank."""
        if not allowed_chunk_ids or top_k <= 0:
            return []

        q = np.asarray(query_vector, dtype=np.float32).reshape(-1)
        if q.shape[0] != self.dimension:
            raise ValueError(f"Query vector dim {q.shape[0]} != {self.dimension}.")

        with self._lock:
            if self._index.ntotal == 0:
                return []

            # Reconstruct exact vectors for the authorized chunk IDs and compute exact IP.
            # This guarantees zero top-k starvation and zero cross-user leakage across all
            # faiss-cpu builds without relying on IDSelector wrapper quirks.
            scored: list[VectorHit] = []
            for cid in allowed_chunk_ids:
                try:
                    vec = self._index.reconstruct(int(cid))
                except RuntimeError:
                    continue
                score = float(np.dot(q, vec))
                scored.append(VectorHit(chunk_id=int(cid), score=score))

            scored.sort(key=lambda hit: hit.score, reverse=True)
            return scored[:top_k]
