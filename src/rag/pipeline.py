from __future__ import annotations

import re
from dataclasses import dataclass
from . import prompts
from .chunker import chunk_documents
from .config import Settings, load_settings
from .embeddings import LocalEmbedder
from .llm import GeminiLLM
from .loader import load_documents
from .vector_store import SearchResult, VectorStore

# Bảng mở rộng truy vấn tiếng Việt: mã lỗi → từ khóa đồng nghĩa
VIETNAMESE_QUERY_EXPANSION: dict[str, list[str]] = {
    "UE": ["mất cân bằng", "rung lắc", "không vắt"],
    "IE": ["không cấp nước", "van nước"],
    "OE": ["không xả nước", "bơm xả", "tắc nước"],
    "PE": ["cảm biến áp lực", "phao áp lực"],
    "DE": ["lỗi cửa", "công tắc cửa", "khóa cửa"],
    "4E": ["van cấp nước", "lỗi cấp nước Samsung"],
    "5E": ["bơm xả", "lỗi xả nước Samsung"],
    "U4": ["mất tín hiệu", "dàn nóng dàn lạnh"],
    "E1": ["lỗi cảm biến nhiệt", "sensor nhiệt độ"],
    "E5": ["lỗi quá tải", "quá dòng compressor"],
    "E15": ["chống tràn", "rơ le tràn", "máy rửa bát"],
    "E24": ["bơm xả máy rửa bát", "tắc xả"],
    "6-BLINK": ["đèn nền", "backlight", "nháy đèn"],
    "6-blink": ["đèn nền", "backlight", "nháy đèn"],
    "2-BLINK": ["bo nguồn", "nguồn tivi", "nháy 2 lần"],
    "4-BLINK": ["bo LD", "LED driver", "nháy 4 lần"],
}


def expand_query(question: str) -> str:
    """Tìm mã lỗi trong câu hỏi rồi append thêm từ đồng nghĩa tiếng Việt."""
    expanded = question
    q_upper = question.upper()
    for code, synonyms in VIETNAMESE_QUERY_EXPANSION.items():
        if code.upper() in q_upper:
            expanded += " " + " ".join(synonyms)
    return expanded


@dataclass
class RAGAnswer:
    answer: str
    sources: list[SearchResult]
    used_gemini: bool = False


class RAGPipeline:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or load_settings()
        self.llm = GeminiLLM(self.settings.api_key, self.settings.chat_model)
        self.embedder = LocalEmbedder(self.settings.embed_model)
        self._store: VectorStore | None = None

    def ingest(self) -> int:
        """Đọc tài liệu trong data/raw/, chia chunk, tạo embedding và lưu vector store."""
        documents = load_documents(self.settings.raw_dir)
        if not documents:
            raise RuntimeError(f"Không tìm thấy tài liệu nào trong {self.settings.raw_dir}")

        chunks = chunk_documents(
            documents, self.settings.chunk_size, self.settings.chunk_overlap
        )
        vectors = self.embedder.embed_documents([c.text for c in chunks])
        metadatas = [
            {
                "text": c.text,
                "source": c.source,
                "page": c.page,
                "index": c.index,
                "error_codes": c.error_codes,
                "devices": c.devices,
                "brands": c.brands,
            }
            for c in chunks
        ]

        store = VectorStore.build(vectors, metadatas)
        store.save(self.settings.store_path)
        self._store = store
        return len(chunks)

    def answer(self, question: str, role: str = "customer", conversation_history: list[dict] | None = None) -> RAGAnswer:
        """Truy vấn Hybrid Retrieve -> Generate theo vai trò Customer / Staff.
        conversation_history: list of {'question': str, 'answer': str} cho multi-turn chat.
        """
        store = self._get_store()

        # Dùng expanded query cho embedding (mở rộng từ khóa), nhưng giữ original cho prompt
        expanded = expand_query(question)
        query_vector = self.embedder.embed_query(expanded)
        results = store.search(
            query_vector=query_vector,
            top_k=self.settings.top_k,
            query_text=question,
            alpha=self.settings.hybrid_alpha,
        )

        if not results or results[0].score < 0.22:
            return RAGAnswer(
                answer="Xin lỗi, hệ thống chưa tìm thấy thông tin khớp trong kho tài liệu kỹ thuật hiện tại. "
                       "Vui lòng mô tả rõ mã lỗi / tên sản phẩm hoặc liên hệ tổng đài Điện Máy Xanh 1900 232 465.",
                sources=[],
                used_gemini=False,
            )

        # Nếu có GEMINI_API_KEY thì gọi Gemini LLM (tự động lùi về Offline nếu API lỗi)
        if self.llm.is_available:
            try:
                context = prompts.build_context(results)
                prompt = prompts.RAG_PROMPT_TEMPLATE.format(context=context, question=question)
                system = prompts.get_system_prompt(role)
                answer_text = self.llm.generate(prompt, system=system)
                return RAGAnswer(answer=answer_text, sources=results, used_gemini=True)
            except Exception as e:
                print(f"[Cảnh báo Gemini API lỗi, chuyển sang chế độ Offline]: {e}")

        # Chế độ Offline Extractive (làm sạch Markdown để hiển thị đẹp trên Web)
        best = results[0]
        clean_lines = []
        for line in best.text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("## "):
                clean_lines.append(f"<b>📌 {line[3:]}</b>")
            elif line.startswith("# "):
                clean_lines.append(f"<b>📘 {line[2:]}</b>")
            else:
                clean_lines.append(line)
        formatted_text = "<br>".join(clean_lines)

        if role == "staff":
            answer_text = (
                f"{formatted_text}<br><br>"
                f"<b>[Thẩm định Bảo hành]:</b> Kiểm tra tem niêm phong, tình trạng không vào nước/cấn móp "
                f"và đối chiếu điều kiện bảo hành trước khi phê duyệt phiếu."
            )
        else:
            answer_text = (
                f"Chào bạn, theo tài liệu hướng dẫn kỹ thuật của hãng, "
                f"bạn có thể tham khảo cách xử lý sau:<br><br>{formatted_text}"
            )

        return RAGAnswer(answer=answer_text, sources=results, used_gemini=False)

    def _get_store(self) -> VectorStore:
        if self._store is None:
            if not self.settings.store_path.exists():
                self.ingest()
            else:
                self._store = VectorStore.load(self.settings.store_path)
        return self._store