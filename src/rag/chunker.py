from __future__ import annotations

import re
from dataclasses import dataclass, field
from .loader import Document

# Bắt đầy đủ mã lỗi 1-3 chữ số: E15, E24, 4E, 5E, 22E, UE, PE, U4, ER-FF, 6-blink...
ERROR_CODE_PATTERN = re.compile(
    r"\b(?:UE|IE|OE|DE|PE|DC|LE|FE|CE|AE|HE|TE|SE|CL|ND|PF|[EUFHCLPA]\d{1,3}|\d{1,2}E|ER-[A-Z]{2}|[2-7]-BLINK)\b",
    re.IGNORECASE,
)

DEVICE_KEYWORDS: dict[str, list[str]] = {
    "may_rua_bat": ["máy rửa bát", "máy rửa chén", "dishwasher"],
    "may_giat": ["máy giặt", "lồng giặt", "washing machine"],
    "tivi": ["tivi", "tv", "bravia", "màn hình", "đèn nền", "backlight", "panel"],
    "tu_lanh": ["tủ lạnh", "ngăn đá", "xả đá", "fridge"],
    "dieu_hoa": ["điều hòa", "máy lạnh", "dàn nóng", "dàn lạnh"],
    "chinh_sach": ["chính sách", "bảo hành", "đổi trả", "khấu hao", "từ chối bảo hành"],
}

BRAND_KEYWORDS: list[str] = [
    "bosch", "lg", "samsung", "sony", "daikin", "electrolux", "panasonic", "toshiba", "sharp"
]


@dataclass
class Chunk:
    """Đoạn văn bản kèm đầy đủ Metadata kỹ thuật để lọc chính xác."""
    source: str
    index: int
    text: str
    page: int = 1
    error_codes: list[str] = field(default_factory=list)
    devices: list[str] = field(default_factory=list)
    brands: list[str] = field(default_factory=list)


def extract_error_codes(text: str) -> list[str]:
    found = {m.group(0).upper() for m in ERROR_CODE_PATTERN.finditer(text)}
    return sorted(found)


def extract_devices(text: str) -> list[str]:
    low = text.lower()
    return sorted([dev for dev, kws in DEVICE_KEYWORDS.items() if any(kw in low for kw in kws)])


def extract_brands(text: str) -> list[str]:
    low = text.lower()
    return sorted([b for b in BRAND_KEYWORDS if re.search(rf"\b{re.escape(b)}\b", low)])


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Chia văn bản ưu tiên ngắt tại cuối câu/đoạn để giữ trọn nghĩa."""
    text = text.strip()
    if not text:
        return []
    if overlap >= chunk_size:
        raise ValueError("overlap phải nhỏ hơn chunk_size")
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + chunk_size, length)
        if end < length:
            for sep in ("\n\n", "\n", ". "):
                pos = text.rfind(sep, start + int(chunk_size * 0.5), end)
                if pos != -1:
                    end = pos + len(sep)
                    break

        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= length:
            break
        start = max(start + 1, end - overlap)

    return chunks


def chunk_documents(
    documents: list[Document], chunk_size: int, overlap: int
) -> list[Chunk]:
    """Tạo Chunk kèm trích xuất tự động Mã lỗi, Dòng thiết bị và Hãng sản xuất."""
    all_chunks: list[Chunk] = []
    for doc in documents:
        clean_source_hint = doc.source.replace("_", " ").replace("-", " ")
        for i, piece in enumerate(chunk_text(doc.text, chunk_size, overlap)):
            combined_meta_text = f"{clean_source_hint} {piece}"
            all_chunks.append(
                Chunk(
                    source=doc.source,
                    index=i,
                    text=piece,
                    page=doc.page,
                    error_codes=extract_error_codes(combined_meta_text),
                    devices=extract_devices(combined_meta_text),
                    brands=extract_brands(combined_meta_text),
                )
            )
    return all_chunks