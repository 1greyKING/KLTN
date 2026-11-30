from __future__ import annotations

import hashlib
from typing import Dict, Tuple
import numpy as np


class LocalEmbedder:
    """Tạo embedding cục bộ bằng sentence-transformers (intfloat/multilingual-e5-small).
    Có cơ chế dự phòng Hashing Vector nếu máy chưa tải được model về cache.
    """

    def __init__(self, model_name: str):
        self.model_name = model_name
        self._is_e5 = "e5" in model_name.lower()
        self._model = None
        # Cache embedding cho query đã hỏi trước đó (tránh tính lại)
        self._query_cache: Dict[str, np.ndarray] = {}
        self._cache_hits: int = 0
        self._cache_misses: int = 0
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(model_name)
        except Exception:
            self._model = None

    def _fallback_encode(self, texts: list[str], dim: int = 384) -> np.ndarray:
        """Vector dự phòng nếu chưa tải được model từ HuggingFace."""
        mat = np.zeros((len(texts), dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for token in text.lower().split():
                idx = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16) % dim
                mat[row, idx] += 1.0
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms[norms == 0] = 1e-12
        return mat / norms

    def _encode(self, texts: list[str]) -> np.ndarray:
        if self._model is None:
            return self._fallback_encode(texts)
        vectors = self._model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )
        return vectors.astype(np.float32)

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        prepared = [f"passage: {t}" for t in texts] if self._is_e5 else texts
        return self._encode(prepared)

    def embed_query(self, text: str) -> np.ndarray:
        # LRU-style cache dựa trên hash của text query
        cache_key = hashlib.sha256(text.encode("utf-8")).hexdigest()
        if cache_key in self._query_cache:
            self._cache_hits += 1
            return self._query_cache[cache_key]
        self._cache_misses += 1
        prepared = f"query: {text}" if self._is_e5 else text
        result = self._encode([prepared])[0]
        # Giới hạn cache tối đa 512 entries (evict oldest nếu đầy)
        if len(self._query_cache) >= 512:
            oldest_key = next(iter(self._query_cache))
            del self._query_cache[oldest_key]
        self._query_cache[cache_key] = result
        return result

    def cache_info(self) -> Dict[str, int]:
        """Trả về thống kê cache: hits, misses, current size."""
        return {
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "size": len(self._query_cache),
            "maxsize": 512,
        }