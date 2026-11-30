from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

_TEXT_SUFFIXES = {".txt", ".md", ".markdown"}


@dataclass
class Document:
    """Một trang hoặc một tài liệu đã đọc vào bộ nhớ kèm số trang để trích dẫn."""
    source: str
    text: str
    page: int = 1


def _read_pdf_pages(path: Path, rel_source: str) -> list[Document]:
    """Đọc PDF theo từng trang riêng biệt để giữ chính xác số trang trích dẫn."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    docs: list[Document] = []
    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            docs.append(Document(source=rel_source, text=text, page=page_num))
    return docs


def seed_default_dmx_corpus(raw_dir: Path) -> None:
    """Tạo bộ tài liệu kỹ thuật & chính sách bảo hành mẫu của Điện Máy Xanh nếu data/raw đang trống."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    if any(p.is_file() and p.suffix.lower() in (_TEXT_SUFFIXES | {".pdf"}) for p in raw_dir.rglob("*")):
        return

    samples = {
        "So_tay_Ky_thuat_May_giat_LG.md": (
            "# Sổ Tay Kỹ Thuật Máy Giặt LG Inverter\n\n"
            "## Mã lỗi UE (Unbalance Error) - Trang 14\n"
            "Hiện tượng: Máy không vắt được, lồng giặt quay lắc mạnh hoặc dừng lại.\n"
            "Nguyên nhân: Quần áo bị dồn vón cục về một phía, khối lượng đồ quá ít/quá nhiều hoặc vị trí đặt máy bị nghiêng.\n"
            "Cách xử lý: (1) Tạm dừng máy, mở nắp tản đều lại quần áo. (2) Đảm bảo lượng đồ khoảng 2/3 lồng giặt. (3) Cân chỉnh lại chân máy.\n\n"
            "## Mã lỗi IE (Inlet Error) - Trang 16\n"
            "Hiện tượng: Máy giặt không cấp nước vào hoặc nước chảy quá yếu.\n"
            "Cách xử lý: Kiểm tra van nước tổng, tháo đầu ống cấp nước vệ sinh lưới lọc cặn bẩn. Nếu hỏng van từ cần thay cụm van cấp nước.\n\n"
            "## Mã lỗi OE (Outlet Error) - Trang 18\n"
            "Hiện tượng: Nước không thoát ra ngoài sau chu trình giặt.\n"
            "Cách xử lý: Kiểm tra ống xả không bị gập, mở nắp bộ lọc cặn góc dưới bên phải vệ sinh rác/tiền xu.\n\n"
            "## Mã lỗi PE (Pressure Sensor Error) - Trang 22\n"
            "Hiện tượng: Máy báo lỗi PE ngay khi bật nguồn hoặc cấp nước tràn lồng.\n"
            "Cách xử lý: Kiểm tra ống dẫn hơi từ lồng giặt lên phao áp lực xem có bị chuột cắn hoặc tuột không; đo điện trở phao áp lực (khoảng 21-24 kHz)."
        ),
        "So_tay_Ky_thuat_May_giat_Samsung_Electrolux.md": (
            "# Sổ Tay Kỹ Thuật Máy Giặt Samsung & Electrolux Inverter\n\n"
            "## Máy giặt Samsung - Mã lỗi 4E / 5E\n"
            "- Lỗi 4E: Lỗi đường cấp nước vào máy giặt Samsung. Kiểm tra áp lực nước và lưới lọc van cấp.\n"
            "- Lỗi 5E: Lỗi xả nước máy giặt Samsung. Vệ sinh hố bơm xả và kiểm tra cánh quạt bơm.\n\n"
            "## Máy giặt Electrolux - Mã lỗi E1, E2, E4\n"
            "- Lỗi E1: Không cấp đủ nước trong thời gian quy định.\n"
            "- Lỗi E2: Lỗi thoát nước chậm hoặc tắc bơm xả.\n"
            "- Lỗi E4: Lỗi công tắc cửa (Door Lock) chưa đóng chặt hoặc hỏng mạch khóa cửa."
        ),
        "Loi_Ky_thuat_Tivi_Sony_Samsung.md": (
            "# Tài Liệu Chẩn Đoán Mã Lỗi Tivi Sony Bravia & Samsung Smart 4K\n\n"
            "## Tivi Sony Bravia - Lỗi nháy đèn đỏ (Blink Codes)\n"
            "- Nháy đèn đỏ 2 lần (2-blink): Lỗi bo nguồn chính (Power Supply Board).\n"
            "- Nháy đèn đỏ 4 lần (4-blink): Lỗi mạch điều khiển đèn nền LD Board hoặc thanh LED.\n"
            "- Nháy đèn đỏ 6 lần (6-blink): Lỗi hệ thống đèn nền Backlight hoặc bo cao áp. Rút nguồn 10 phút kiểm tra lại; nếu vẫn nháy 6 nhịp cần thay thanh LED/bo cao áp.\n\n"
            "## Tivi Samsung Smart 4K\n"
            "- Lỗi sọc màn hình (SOC-SCREEN) / Mất hình còn tiếng (NO-DISPLAY): Kiểm tra cáp LVDS/T-Con, đo áp VGH/VGL trên panel màn hình."
        ),
        "So_tay_Dieu_hoa_Daikin_Tu_lanh.md": (
            "# Sổ Tay Kỹ Thuật Điều Hòa Daikin & Tủ Lạnh Inverter\n\n"
            "## Điều hòa Daikin Inverter - Mã lỗi E1, E5, U4\n"
            "- Lỗi U4: Lỗi đường truyền tín hiệu giữa dàn nóng và dàn lạnh. Kiểm tra dây tín hiệu F1-F2 xem có bị đứt, chuột cắn hoặc đấu sai cực.\n"
            "- Lỗi E1: Lỗi bo mạch điều khiển dàn lạnh.\n"
            "- Lỗi E5: Quá tải máy nén Inverter hoặc thiếu gas/nghẹt tiết lưu.\n\n"
            "## Tủ lạnh Samsung / LG Inverter\n"
            "- Lỗi 22E (Samsung) / ER-FF (LG): Lỗi quạt dàn lạnh ngăn đá khiến tủ không làm lạnh được.\n"
            "- Lỗi ER-DH (LG): Lỗi hệ thống xả đá (cảm biến nhiệt độ hoặc điện trở xả đá)."
        ),
        "Chinh_Sach_Bao_Hanh_DMX_2026.md": (
            "# Chính Sách Bảo Hành & Đổi Trả Điện Máy Xanh (Cập nhật 2026)\n\n"
            "## 1. Chính sách 1 đổi 1 trong 30 ngày đầu\n"
            "Sản phẩm điện tử, điện lạnh mua mới tại Điện Máy Xanh được áp dụng 1 đổi 1 sản phẩm cùng model trong 30 ngày đầu tiên nếu phát sinh lỗi kỹ thuật từ nhà sản xuất (có biên bản xác nhận của kỹ thuật viên hãng).\n\n"
            "## 2. Bảo hành sửa chữa chính hãng\n"
            "Từ tháng thứ 2 trở đi (trong thời hạn bảo hành 12-24 tháng tùy hãng), khách hàng được sửa chữa và thay thế linh kiện lỗi miễn phí.\n\n"
            "## 3. Điều kiện từ chối bảo hành (Khấu hao & Lỗi người dùng)\n"
            "Từ chối bảo hành miễn phí đối với các trường hợp: (1) Màn hình tivi bị nứt vỡ, cấn móp do ngoại lực va đập; (2) Bo mạch bị vào nước, ẩm ướt, côn trùng xâm nhập; (3) Sản phẩm đã bị tháo mở, sửa chữa bởi bên thứ ba không thuộc ủy quyền của hãng."
        ),
    }

    for filename, content in samples.items():
        (raw_dir / filename).write_text(content, encoding="utf-8")


import re

def _split_markdown_sections(text: str, rel_source: str) -> list[Document]:
    """Tách tài liệu Markdown theo từng đề mục (##) và bắt đúng số trang nếu có."""
    sections = re.split(r"(?=^##\s+)", text, flags=re.MULTILINE)
    docs: list[Document] = []
    for sec in sections:
        sec = sec.strip()
        if not sec:
            continue
        page_match = re.search(r"Trang\s+(\d+)", sec, re.IGNORECASE)
        page_num = int(page_match.group(1)) if page_match else 1
        docs.append(Document(source=rel_source, text=sec, page=page_num))
    return docs or [Document(source=rel_source, text=text, page=1)]


def load_documents(raw_dir: Path) -> list[Document]:
    """Duyệt đệ quy thư mục raw_dir, đọc mọi file .pdf, .md, .txt kèm thông tin trang."""
    seed_default_dmx_corpus(raw_dir)
    documents: list[Document] = []
    if not raw_dir.exists():
        return documents

    for path in sorted(raw_dir.rglob("*")):
        if not path.is_file():
            continue

        suffix = path.suffix.lower()
        rel_source = str(path.relative_to(raw_dir))

        if suffix in {".md", ".markdown"}:
            text = path.read_text(encoding="utf-8").strip()
            if text:
                documents.extend(_split_markdown_sections(text, rel_source))
        elif suffix == ".txt":
            text = path.read_text(encoding="utf-8").strip()
            if text:
                documents.append(Document(source=rel_source, text=text, page=1))
        elif suffix == ".pdf":
            documents.extend(_read_pdf_pages(path, rel_source))

    return documents