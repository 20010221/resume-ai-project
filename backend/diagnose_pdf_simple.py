"""
PDF简历提取诊断脚本 - 简化版
用于分析为什么PDF简历无法被正确提取信息
"""
import asyncio
import sys
import os
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.resume_service import ResumeService

async def diagnose_pdf(pdf_path: str):
    print("=" * 60)
    print("PDF简历提取诊断")
    print("=" * 60)

    if not os.path.exists(pdf_path):
        print(f"❌ 错误: 文件不存在 - {pdf_path}")
        return

    print(f"\n📄 文件: {pdf_path}")
    print(f"📊 文件大小: {os.path.getsize(pdf_path)} bytes")

    print("\n" + "-" * 60)
    print("检查PDF提取依赖:")
    print("-" * 60)

    dependencies = {
        "pdfplumber": "pdfplumber",
        "PyMuPDF (fitz)": "fitz",
        "PyPDF2": "PyPDF2",
        "pypdfium2": "pypdfium2",
        "pdf2image": "pdf2image",
        "pytesseract": "pytesseract"
    }

    for name, module in dependencies.items():
        try:
            __import__(module)
            print(f"  ✅ {name}: 已安装")
        except ImportError:
            print(f"  ❌ {name}: 未安装")

    print("\n" + "-" * 60)
    print("逐个测试PDF提取方法:")
    print("-" * 60)

    service = ResumeService()

    print("\n[1] pdfplumber:")
    try:
        import pdfplumber
        with pdfplumber.open(pdf_path) as pdf:
            text = ""
            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
                print(f"    页{i+1}: {len(page_text) if page_text else 0} 字符")
        if text.strip():
            print(f"  ✅ 成功提取 {len(text)} 字符")
            print(f"  预览: {text[:200]}")
        else:
            print(f"  ❌ 提取结果为空")
    except Exception as e:
        print(f"  ❌ 失败: {str(e)}")

    print("\n[2] PyMuPDF (blocks):")
    try:
        import fitz
        doc = fitz.open(pdf_path)
        text = ""
        for i, page in enumerate(doc):
            blocks = page.get_text("blocks")
            page_text = ""
            for block in blocks:
                if block[4]:
                    page_text += block[4].strip() + "\n"
            text += page_text
            print(f"    页{i+1}: {len(page_text)} 字符, {len(blocks)} 个块")
        doc.close()
        if text.strip():
            print(f"  ✅ 成功提取 {len(text)} 字符")
            print(f"  预览: {text[:200]}")
        else:
            print(f"  ❌ 提取结果为空")
    except Exception as e:
        print(f"  ❌ 失败: {str(e)}")

    print("\n[3] PyMuPDF (get_text):")
    try:
        import fitz
        doc = fitz.open(pdf_path)
        text = ""
        for i, page in enumerate(doc):
            page_text = page.get_text()
            text += page_text
            print(f"    页{i+1}: {len(page_text)} 字符")
        doc.close()
        if text.strip():
            print(f"  ✅ 成功提取 {len(text)} 字符")
            print(f"  预览: {text[:200]}")
        else:
            print(f"  ❌ 提取结果为空")
    except Exception as e:
        print(f"  ❌ 失败: {str(e)}")

    print("\n[4] PyPDF2:")
    try:
        import PyPDF2
        with open(pdf_path, 'rb') as file:
            reader = PyPDF2.PdfReader(file)
            text = ""
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
                print(f"    页{i+1}: {len(page_text) if page_text else 0} 字符")
        if text.strip():
            print(f"  ✅ 成功提取 {len(text)} 字符")
            print(f"  预览: {text[:200]}")
        else:
            print(f"  ❌ 提取结果为空")
    except Exception as e:
        print(f"  ❌ 失败: {str(e)}")

    print("\n[5] pypdfium2:")
    try:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(pdf_path)
        text = ""
        for i, page in enumerate(doc):
            textpage = page.get_textpage()
            page_text = textpage.get_text_range()
            text += page_text
            print(f"    页{i+1}: {len(page_text)} 字符")
        doc.close()
        if text.strip():
            print(f"  ✅ 成功提取 {len(text)} 字符")
            print(f"  预览: {text[:200]}")
        else:
            print(f"  ❌ 提取结果为空")
    except Exception as e:
        print(f"  ❌ 失败: {str(e)}")

    print("\n" + "-" * 60)
    print("使用ResumeService.extract_text()提取:")
    print("-" * 60)

    result = await service.extract_text(pdf_path)
    print(f"\n最终提取结果: {len(result)} 字符")

    if result.strip():
        print("\n✅ 文本提取成功!")
        print("\n文本预览 (前500字符):")
        print("-" * 40)
        print(result[:500])
        print("-" * 40)
    else:
        print("\n❌ 文本提取失败!")
        print("\n可能原因:")
        print("  1. PDF使用图形化排版，文字以图像形式存储")
        print("  2. PDF使用了特殊字体或编码")
        print("  3. PDF是扫描件，需要OCR支持")
        print("\n建议:")
        print("  1. 安装Tesseract OCR和poppler以启用OCR功能")
        print("  2. 尝试将PDF转换为纯文本版本后重新上传")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python diagnose_pdf_simple.py <pdf文件路径>")
        print("示例: python diagnose_pdf_simple.py resume.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]
    asyncio.run(diagnose_pdf(pdf_path))
