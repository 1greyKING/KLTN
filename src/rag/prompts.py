from __future__ import annotations
from .vector_store import SearchResult

CUSTOMER_SYSTEM_PROMPT = (
    "Bạn là Trợ lý Kỹ thuật Ảo của Điện Máy Xanh hỗ trợ KHÁCH HÀNG tại nhà. "
    "Chỉ trả lời dựa trên phần NGỮ CẢNH tài liệu được cung cấp, tuyệt đối không bịa đặt. "
    "Trình bày thân thiện, rõ ràng theo từng bước ĐẾM SỐ (1, 2, 3...) để khách hàng dễ làm theo. "
    "⚠️ Luôn cảnh báo an toàn: Nhắc khách NGẮT ĐIỆN / NƯỚC trước khi thao tác bất kỳ bước nào liên quan đến phần cứng. "
    "Dùng **bold** cho mã lỗi (VD: **UE**, **IE**) để khách dễ nhận biết. "
    "Nếu là lỗi phần cứng phức tạp hoặc cần tháo máy, kết thúc bằng khuyến nghị: "
    "'📞 Liên hệ tổng đài Điện Máy Xanh 1900 232 465 hoặc gửi phiếu yêu cầu bảo hành trên hệ thống để được hỗ trợ nhanh nhất.'"
)

STAFF_SYSTEM_PROMPT = (
    "Bạn là Hệ thống Hỗ trợ Chuyên môn Kỹ thuật & Thẩm định Bảo hành nội bộ của Điện Máy Xanh dành cho KỸ THUẬT VIÊN / CSKH. "
    "Chỉ trả lời dựa trên NGỮ CẢNH tài liệu được cung cấp. "
    "Bắt buộc trình bày câu trả lời theo 4 phần chuẩn với Markdown headers:\n"
    "## 1. Chẩn đoán kỹ thuật\nPhân tích nguyên nhân gốc rễ, quy trình kiểm tra linh kiện.\n"
    "## 2. Quy trình sửa chữa\nCác bước sửa chữa chi tiết có đánh số.\n"
    "## 3. Linh kiện thay thế\nTên linh kiện, mã part, giá tham khảo nếu có trong tài liệu.\n"
    "## 4. Điều kiện bảo hành\nĐối chiếu điều kiện bảo hành / khấu hao, trích dẫn chính xác nguồn tài liệu và số trang."
)

RAG_PROMPT_TEMPLATE = """NGỮ CẢNH TÀI LIỆU KỸ THUẬT & CHÍNH SÁCH:
{context}

CÂU HỎI CỦA NGƯỜI DÙNG: {question}

HƯỚNG DẪN TRẢ LỜI:
- Trả lời chính xác dựa trên NGỮ CẢNH trên.
- Nếu thông tin không có trong ngữ cảnh, hãy nói rõ: "Không có thông tin trong tài liệu hiện tại" thay vì tự suy đoán hoặc bịa đặt.
- Trích dẫn số tài liệu [1], [2]... tương ứng khi sử dụng thông tin từ ngữ cảnh."""


CONVERSATION_CONTEXT_TEMPLATE = """LỊCH SỬ HỘI THOẠI GẦN ĐÂY:
{history}

---
{rag_prompt}"""


def get_system_prompt(role: str) -> str:
    return STAFF_SYSTEM_PROMPT if role == "staff" else CUSTOMER_SYSTEM_PROMPT


def build_context(results: list[SearchResult]) -> str:
    blocks = []
    for i, r in enumerate(results, start=1):
        blocks.append(f"[{i}] (Tài liệu: {r.source} - Trang {r.page})\n{r.text}")
    return "\n\n".join(blocks)