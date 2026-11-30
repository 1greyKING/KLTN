import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from rag.pipeline import RAGPipeline


def main() -> None:
    pipeline = RAGPipeline()
    question = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else input("❓ Câu hỏi kỹ thuật: ").strip()
    if not question:
        return
    res = pipeline.answer(question, role="staff")
    print("\n🤖 Trả lời:\n", res.answer)
    print("\n📚 Nguồn trích dẫn:")
    for i, s in enumerate(res.sources, 1):
        print(f"  [{i}] {s.source} (Trang {s.page}) - Điểm Hybrid: {s.score:.3f}")


if __name__ == "__main__":
    main()