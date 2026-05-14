import asyncio
import sys
import os
import logging
import tempfile

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import get_supabase
from app.services.resume_service import ResumeService

async def main():
    candidate_id = 117

    print("=" * 60)
    print(f"测试候选人 {candidate_id} 的简历提取")
    print("=" * 60)

    supabase = get_supabase()

    response = supabase.table("candidates").select("*").eq("id", candidate_id).execute()
    if not response.data:
        print(f"候选人 {candidate_id} 不存在")
        return

    candidate = response.data[0]
    print(f"\n候选人信息:")
    print(f"  姓名: {candidate.get('name')}")
    print(f"  状态: {candidate.get('status')}")
    print(f"  分数: {candidate.get('score')}")
    print(f"  简历路径: {candidate.get('resume_path')}")

    resume_path = candidate.get('resume_path')
    if not resume_path:
        print("\n该候选人没有简历文件")
        return

    try:
        if resume_path.startswith("supabase://"):
            filename = resume_path.replace("supabase://", "")
        else:
            filename = resume_path

        print(f"\n文件名: {filename}")

        file_content = supabase.storage.from_("resumes").download(filename)

        file_extension = os.path.splitext(filename)[1].lower() or ".pdf"
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
            temp_file.write(file_content)
            temp_path = temp_file.name

        print(f"下载成功，大小: {len(file_content)} bytes")

        print("\n测试PDF提取方法:")

        # 1. pdfplumber
        try:
            import pdfplumber
            with pdfplumber.open(temp_path) as pdf:
                t = ""
                for i, page in enumerate(pdf.pages):
                    pt = page.extract_text()
                    if pt:
                        t += pt + "\n"
                    print(f"    pdfplumber 页{i+1}: {len(pt) if pt else 0} 字符")
            print(f"  [1] pdfplumber: {len(t)} 字符")
            if t.strip():
                print(f"      预览: {t[:200]}")
        except Exception as e:
            print(f"  [1] pdfplumber: 失败 - {str(e)[:80]}")

        # 2. PyMuPDF blocks
        try:
            import fitz
            doc = fitz.open(temp_path)
            t = ""
            for i, page in enumerate(doc):
                blocks = page.get_text("blocks")
                page_text = ""
                for block in blocks:
                    if block[4]:
                        page_text += block[4].strip() + "\n"
                t += page_text
                print(f"    PyMuPDF blocks 页{i+1}: {len(page_text)} 字符")
            doc.close()
            print(f"  [2] PyMuPDF (blocks): {len(t)} 字符")
        except Exception as e:
            print(f"  [2] PyMuPDF (blocks): 失败 - {str(e)[:80]}")

        # 3. PyMuPDF get_text
        try:
            import fitz
            doc = fitz.open(temp_path)
            t = ""
            for i, page in enumerate(doc):
                pt = page.get_text()
                t += pt
                print(f"    PyMuPDF get_text 页{i+1}: {len(pt)} 字符")
            doc.close()
            print(f"  [3] PyMuPDF (get_text): {len(t)} 字符")
        except Exception as e:
            print(f"  [3] PyMuPDF (get_text): 失败 - {str(e)[:80]}")

        # 4. PyPDF2
        try:
            import PyPDF2
            with open(temp_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                t = ""
                for i, page in enumerate(reader.pages):
                    pt = page.extract_text()
                    if pt:
                        t += pt + "\n"
                    print(f"    PyPDF2 页{i+1}: {len(pt) if pt else 0} 字符")
            print(f"  [4] PyPDF2: {len(t)} 字符")
        except Exception as e:
            print(f"  [4] PyPDF2: 失败 - {str(e)[:80]}")

        # 5. pypdfium2
        try:
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(temp_path)
            t = ""
            for i, page in enumerate(doc):
                pt = page.get_textpage().get_text_range()
                t += pt
                print(f"    pypdfium2 页{i+1}: {len(pt)} 字符")
            doc.close()
            print(f"  [5] pypdfium2: {len(t)} 字符")
        except Exception as e:
            print(f"  [5] pypdfium2: 失败 - {str(e)[:80]}")

        # 使用ResumeService
        print("\n使用ResumeService.extract_text():")
        service = ResumeService(supabase)
        text = await service.extract_text(temp_path)
        print(f"  结果: {len(text)} 字符")

        if text.strip():
            print(f"\n✅ 提取成功!")
            print(f"\n文本预览 (前500字符):")
            print("-" * 40)
            print(text[:500])
            print("-" * 40)
        else:
            print(f"\n❌ 提取失败!")

        if os.path.exists(temp_path):
            os.remove(temp_path)

    except Exception as e:
        print(f"错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
