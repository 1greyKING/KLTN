from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Thư mục gốc của dự án `doan/` (lùi 2 cấp từ src/rag/config.py)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    api_key: str
    chat_model: str
    embed_model: str
    raw_dir: Path
    store_path: Path
    chunk_size: int
    chunk_overlap: int
    top_k: int
    hybrid_alpha: float


def load_settings() -> Settings:
    """Đọc cấu hình từ .env. Không báo lỗi nếu thiếu GEMINI_API_KEY để hỗ trợ chạy offline."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    data_dir = PROJECT_ROOT / "data"

    return Settings(
        api_key=api_key,
        chat_model=os.getenv("GEMINI_CHAT_MODEL", "gemini-flash-latest"),
        embed_model=os.getenv("EMBED_MODEL", "intfloat/multilingual-e5-small"),
        raw_dir=data_dir / "raw",
        store_path=data_dir / "processed" / "vector_store.npz",
        chunk_size=int(os.getenv("RAG_CHUNK_SIZE", "800")),
        chunk_overlap=int(os.getenv("RAG_CHUNK_OVERLAP", "120")),
        top_k=int(os.getenv("RAG_TOP_K", "4")),
        hybrid_alpha=float(os.getenv("RAG_HYBRID_ALPHA", "0.7")),
    )