from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from .chunker import extract_error_codes, extract_devices, extract_brands

VIETNAMESE_STOPWORDS = {
    "là", "và", "của", "có", "được", "cho", "các", "một", "này", "đó",
    "với", "không", "trong", "từ", "hay", "bị", "khi", "về", "nhưng",
    "rồi", "thì", "sao", "gì", "nào", "tôi", "bạn", "như", "đã", "sẽ",
    "thế", "xử", "lý", "báo", "lỗi", "máy",
}


@dataclass
class SearchResult:
    """Kết quả tìm kiếm Hybrid đã qua bước Rerank Metadata."""
    text: str
    source: str
    score: float
    page: int = 1


class VectorStore:
    def __init__(self, vectors: np.ndarray, metadatas: list[dict]):
        self._vectors = vectors
        self._metadatas = metadatas

    @staticmethod
    def _normalize(matrix: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1e-12
        return matrix / norms

    @classmethod
    def build(cls, vectors: np.ndarray, metadatas: list[dict]) -> "VectorStore":
        return cls(cls._normalize(vectors.astype(np.float32)), metadatas)

    def _rerank_score(self, dense_score: float, query_text: str, meta: dict, alpha: float) -> float:
        """Tính điểm tổng hợp: Dense E5 + Khớp mã lỗi + Metadata Thiết bị & Hãng."""
        q_lower = query_text.lower()
        content_lower = meta.get("text", "").lower()
        source_lower = meta.get("source", "").lower()

        # 1. Điểm khớp từ khóa & mã lỗi chính xác
        q_codes = set(extract_error_codes(query_text))
        doc_codes = set(meta.get("error_codes", []))
        if q_codes and (q_codes & doc_codes):
            kw_score = 1.0
        else:
            keywords = [w for w in q_lower.split() if w not in VIETNAMESE_STOPWORDS and len(w) >= 2]
            if keywords:
                hits = sum(
                    1.2 if kw in source_lower else (1.0 if kw in content_lower else 0.0)
                    for kw in keywords
                )
                kw_score = min(hits / len(keywords), 1.0)
            else:
                kw_score = 0.0

        base_score = alpha * dense_score + (1.0 - alpha) * kw_score

        # 2. Metadata Alignment (Thưởng/Phạt theo Dòng thiết bị & Hãng sản xuất)
        q_devices = set(extract_devices(query_text))
        c_devices = set(meta.get("devices", []))
        if q_devices and c_devices and "chinh_sach" not in c_devices:
            if q_devices & c_devices:
                base_score += 0.15  # Khớp đúng dòng thiết bị (VD: cùng là máy rửa bát)
            else:
                base_score -= 0.35  # Phạt nặng nếu lệch thiết bị (VD: hỏi máy rửa bát nhưng ra máy giặt)

        q_brands = set(extract_brands(query_text))
        c_brands = set(meta.get("brands", []))
        if q_brands and c_brands:
            if q_brands & c_brands:
                base_score += 0.12  # Khớp đúng hãng (VD: Bosch)
            else:
                base_score -= 0.20  # Phạt nếu khác hãng (VD: Bosch vs LG)

        return float(max(0.0, min(base_score, 1.25)))

    def search(
        self,
        query_vector: np.ndarray,
        top_k: int,
        query_text: str | None = None,
        alpha: float = 0.7,
    ) -> list[SearchResult]:
        if not self._metadatas:
            return []

        q = query_vector.astype(np.float32)
        q = q / (np.linalg.norm(q) + 1e-12)
        dense_scores = self._vectors @ q

        final_scores = np.zeros(len(self._metadatas), dtype=np.float32)
        for i, meta in enumerate(self._metadatas):
            d_score = float(dense_scores[i])
            if query_text:
                final_scores[i] = self._rerank_score(d_score, query_text, meta, alpha)
            else:
                final_scores[i] = d_score

        top_idx = np.argsort(-final_scores)[:top_k]
        best_score = float(final_scores[top_idx[0]]) if len(top_idx) > 0 else 0.0

        results: list[SearchResult] = []
        for idx_pos, i in enumerate(top_idx):
            score = float(final_scores[i])
            # Cắt bỏ các kết quả nhiễu phía sau nếu điểm tụt quá sâu so với kết quả #1
            if idx_pos > 0 and (score < 0.45 or score < best_score - 0.18):
                continue
            meta = self._metadatas[int(i)]
            results.append(
                SearchResult(
                    text=meta["text"],
                    source=meta["source"],
                    score=score,
                    page=int(meta.get("page", 1)),
                )
            )
        return results

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, vectors=self._vectors)
        meta_path = path.with_suffix(".meta.json")
        meta_path.write_text(
            json.dumps(self._metadatas, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: Path) -> "VectorStore":
        if not path.exists():
            raise FileNotFoundError(
                f"Chưa có vector store tại {path}. Hãy chạy: python scripts/ingest.py"
            )
        data = np.load(path)
        meta_path = path.with_suffix(".meta.json")
        metadatas = json.loads(meta_path.read_text(encoding="utf-8"))
        return cls(data["vectors"], metadatas)