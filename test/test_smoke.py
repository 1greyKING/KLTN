import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rag.chunker import chunk_text, extract_error_codes
from rag.vector_store import VectorStore


def test_chunk_text_respects_size_and_overlap():
    text = "a" * 1000
    chunks = chunk_text(text, chunk_size=300, overlap=50)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)
    assert chunks[1][:50] == chunks[0][-50:]


def test_extract_error_codes_dmx():
    codes = extract_error_codes("Máy giặt LG báo lỗi UE hoặc PE, tivi Sony nháy 6-blink")
    assert set(codes) == {"UE", "PE", "6-BLINK"}


def test_vector_store_hybrid_search():
    vectors = np.array([[1, 0, 0], [0, 1, 0], [0.9, 0.1, 0]], dtype=np.float32)
    metas = [
        {"text": "Lỗi UE máy giặt LG", "source": "lg.pdf", "page": 14, "error_codes": ["UE"]},
        {"text": "Lỗi U4 điều hòa Daikin", "source": "daikin.pdf", "page": 10, "error_codes": ["U4"]},
        {"text": "Chính sách bảo hành", "source": "policy.pdf", "page": 3, "error_codes": []},
    ]
    store = VectorStore.build(vectors, metas)
    results = store.search(np.array([1, 0, 0], dtype=np.float32), top_k=2, query_text="lỗi UE")
    assert results[0].source == "lg.pdf"
    assert results[0].page == 14