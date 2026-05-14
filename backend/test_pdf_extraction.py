import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.resume_service import ResumeService

async def test_pdf_extraction(pdf_path: str):
    if not os.path.exists(pdf_path):
        print(f"错误: 文件不存在 - {pdf_path}")
        return

    print(f"正在测试PDF提取: {pdf_path}")
    print("=" * 50)

    service = ResumeService()
    result = await service.extract_text(pdf_path)

    print(f"\n提取结果:")
    print(f"  文本长度: {len(result)} 字符")

    if result.strip():
        print(f"\n文本预览 (前500字符):")
        print("-" * 50)
        print(result[:500])
        print("-" * 50)
        print("\n✅ PDF提取成功!")
    else:
        print("\n❌ PDF提取失败 - 未获取到任何文本")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python test_pdf_extraction.py <pdf文件路径>")
        print("示例: python test_pdf_extraction.py resume.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]
    asyncio.run(test_pdf_extraction(pdf_path))
