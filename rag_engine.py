import sys
import time
from pathlib import Path
from typing import Dict, Any, Optional

# Đảm bảo import được package `src/rag`
ROOT_DIR = Path(__file__).resolve().parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from rag.pipeline import RAGPipeline  # noqa: E402

# Danh mục tra cứu nhanh linh kiện thay thế cho Kỹ thuật viên
SPARE_PARTS_CATALOG: Dict[str, Dict[str, str]] = {
    "UE": {
        "part_code": "BAL-RING-LG11",
        "part_name": "Vòng cân bằng chất lỏng & thụt giảm chấn lồng giặt",
        "price": "180.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "30 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "IE": {
        "part_code": "VALVE-LG-INV24",
        "part_name": "Cụm van từ cấp nước đôi máy giặt Inverter",
        "price": "320.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "25 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "OE": {
        "part_code": "PUMP-DRN-30W",
        "part_name": "Bơm xả nước đồng trục máy giặt cửa ngang",
        "price": "280.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "30 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "PE": {
        "part_code": "SEN-PRS-LG5V",
        "part_name": "Cảm biến phao áp lực nước điện tử máy giặt",
        "price": "250.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "20 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "4E": {
        "part_code": "VALVE-SAM-2W",
        "part_name": "Cụm van cấp nước máy giặt Samsung Inverter",
        "price": "300.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "25 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "5E": {
        "part_code": "PUMP-SAM-40W",
        "part_name": "Cụm bơm thoát nước thải máy giặt Samsung",
        "price": "290.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "30 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "U4": {
        "part_code": "WIRE-DAIKIN-F1F2",
        "part_name": "Dây cáp tín hiệu điều khiển chống nhiễu F1-F2 Daikin",
        "price": "180.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "40 phút",
        "stock_status": "Có sẵn tại kho vùng",
    },
    "6-BLINK": {
        "part_code": "LED-SONY-55X",
        "part_name": "Bộ thanh LED nền Backlight Tivi Sony 55 inch",
        "price": "1.150.000 VNĐ",
        "warranty_period": "06 tháng",
        "labor_time": "60 phút",
        "stock_status": "Có sẵn tại kho vùng",
    },
    "2-BLINK": {
        "part_code": "PWR-SONY-55A",
        "part_name": "Bo mạch nguồn chính Power Board Tivi Sony",
        "price": "850.000 VNĐ",
        "warranty_period": "06 tháng",
        "labor_time": "45 phút",
        "stock_status": "Có sẵn tại trạm bảo hành",
    },
    "4-BLINK": {
        "part_code": "LD-SONY-DRV",
        "part_name": "Bo mạch điều khiển LED Driver LD Tivi Sony",
        "price": "950.000 VNĐ",
        "warranty_period": "06 tháng",
        "labor_time": "45 phút",
        "stock_status": "Có sẵn tại kho vùng",
    },
    "E15": {
        "part_code": "SW-AQUA-BOSCH",
        "part_name": "Cảm biến phao công tắc chống tràn đáy máy Bosch",
        "price": "450.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "35 phút",
        "stock_status": "Có sẵn tại kho vùng",
    },
    "E24": {
        "part_code": "PUMP-BOSCH-BLDC",
        "part_name": "Cụm bơm xả nước thải không chổi than máy rửa bát Bosch",
        "price": "520.000 VNĐ",
        "warranty_period": "12 tháng",
        "labor_time": "40 phút",
        "stock_status": "Có sẵn tại kho vùng",
    },
}


class RAGEngineAdapter:
    """Lớp cầu nối giúp giao diện Web FastAPI sử dụng trực tiếp lõi RAG_FROM_ZERO."""

    def __init__(self):
        self.pipeline = RAGPipeline()
        # Tự động nạp dữ liệu nếu chưa có vector_store.npz
        self.pipeline._get_store()
        # In-memory FAQ Cache với TTL 300 giây (5 phút)
        self._faq_cache: Dict[str, Dict[str, Any]] = {}
        self._cache_ttl = 300.0

    def _detect_spare_part(self, question: str, top_text: str) -> Optional[Dict[str, str]]:
        combined = f"{question} {top_text}".upper()
        for code, part_info in SPARE_PARTS_CATALOG.items():
            if code in combined:
                return part_info
        return None

    def query(self, question: str, role: str = "customer", conversation_history: list[dict] | None = None) -> Dict[str, Any]:
        # Kiểm tra FAQ Cache (nếu không có conversation history)
        cache_key = f"{role}:{question.strip().lower()}"
        now = time.time()
        if not conversation_history and cache_key in self._faq_cache:
            entry = self._faq_cache[cache_key]
            if now - entry["timestamp"] < self._cache_ttl:
                cached_res = dict(entry["data"])
                cached_res["cached"] = True
                cached_res["latency_seconds"] = 0.005
                return cached_res

        start_time = time.time()
        rag_res = self.pipeline.answer(
            question=question,
            role=role,
            conversation_history=conversation_history
        )

        answer_html = rag_res.answer.replace("\n", "<br>")
        # Chỉ lấy tối đa 2 nguồn cho Staff (1 cho Customer) nếu nguồn đó thực sự đạt độ liên quan cao
        max_cites = 2 if role == "staff" else 1
        citations = [
            {
                "document": s.source,
                "page": s.page,
                "snippet": s.text[:120] + ("..." if len(s.text) > 120 else ""),
                "score": round(s.score, 3),
            }
            for s in rag_res.sources[:max_cites]
            if s.score >= 0.45
        ]

        top_text = rag_res.sources[0].text if rag_res.sources else ""
        spare_parts = self._detect_spare_part(question, top_text) if role == "staff" else None

        engine_label = (
            f"RAG-From-Zero + {self.pipeline.settings.chat_model}"
            if rag_res.used_gemini
            else "RAG-From-Zero (Local E5 Hybrid)"
        )

        response_payload = {
            "answer": answer_html,
            "citations": citations,
            "spare_parts": spare_parts,
            "latency_seconds": round(time.time() - start_time, 3),
            "model_used": engine_label,
            "cached": False,
        }

        # Lưu cache nếu không có conversation_history
        if not conversation_history:
            self._faq_cache[cache_key] = {
                "timestamp": now,
                "data": response_payload
            }
            if len(self._faq_cache) > 256:
                oldest_k = next(iter(self._faq_cache))
                del self._faq_cache[oldest_k]

        return response_payload

    def get_cache_stats(self) -> Dict[str, Any]:
        """Trả về thông tin bộ nhớ đệm FAQ & Vector store."""
        embed_stats = self.pipeline.embedder.cache_info() if hasattr(self.pipeline.embedder, "cache_info") else {}
        return {
            "faq_cached_items": len(self._faq_cache),
            "embed_cache": embed_stats,
        }

    def reingest(self) -> int:
        self._faq_cache.clear()
        return self.pipeline.ingest()


rag_service = RAGEngineAdapter()