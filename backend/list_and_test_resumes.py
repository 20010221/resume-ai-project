"""
列出最近的候选人并测试简历提取
"""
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
    print("=" * 60)
    print("列出最近的候选人")
    print("=" * 60)

    supabase = get_supabase()

    # 获取最近5个候选人
    response = supabase.table("candidates").select("id, name, email, status, score, resume_path, created_at").order("created_at", desc=True).limit(5).execute()

    if not response.data:
        print("没有找到候选人")
        return

    print(f"\n找到 {len(response.data)} 个候选人:\n")

    for c in response.data:
        print(f"ID: {c['id']}, 姓名: {c['name']}, 状态: {c['status']}, 分数: {c['score']}, 简历: {'有' if c.get('resume_path') else '无'}")

    # 找到有简历的候选人
    candidates_with_resume = [c for c in response.data if c.get('resume_path')]

    if not candidates_with_resume:
        print("\n没有找到有简历的候选人")
        return

    # 测试第一个有简历的候选人
    candidate = candidates_with_resume[0]
    print(f"\n" + "=" * 60)
    print(f"测试候选人 {candidate['id']} ({candidate['name']}) 的简历")
    print("=" * 60)

    resume_path = candidate['resume_path']
    print(f"简历路径: {resume_path}")

    try:
        # 下载简历
        if resume_path.startswith("supabase://"):
            filename = resume_path.replace("supabase://", "")
        elif resume_path.startswith("http"):
            filename = resume_path.split("/")[-1].split("?")[0]
        else:
            filename = resume_path

        print(f"文件名: {filename}")

        file_content = supabase.storage.from_("resumes").download(filename)

        file_extension = os.path.splitext(filename)[1].lower() or ".pdf"
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
            temp_file.write(file_content)
            temp_path = temp_file.name

        print(f"下载成功，大小: {len(file_content)} bytes")

        # 测试提取
        print("\n测试PDF提取方法:")

        # 1. pdfplumber
        try:
            import pdfplumber
            with pdfplumber.open(temp_path) as pdf:
                t = ""
                for page in pdf.pages:
                    pt = page.extract_text()
                    if pt:
                        t += pt + "\n"
            print(f"  [1] pdfplumber: {len(t)} 字符")
        except Exception as e:
            print(f"  [1] pdfplumber: 失败 - {str(e)[:80]}")

        # 2. PyMuPDF blocks
        try:
            import fitz
            doc = fitz.open(temp_path)
            t = ""
            for page in doc:
                blocks = page.get_text("blocks")
                for block in blocks:
                    if block[4]:
                        t += block[4].strip() + "\n"
            doc.close()
            print(f"  [2] PyMuPDF (blocks): {len(t)} 字符")
        except Exception as e:
            print(f"  [2] PyMuPDF (blocks): 失败 - {str(e)[:80]}")

        # 3. PyMuPDF get_text
        try:
            import fitz
            doc = fitz.open(temp_path)
            t = ""
            for page in doc:
                t += page.get_text() + "\n"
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
                for page in reader.pages:
                    pt = page.extract_text()
                    if pt:
                        t += pt + "\n"
            print(f"  [4] PyPDF2: {len(t)} 字符")
        except Exception as e:
            print(f"  [4] PyPDF2: 失败 - {str(e)[:80]}")

        # 5. pypdfium2
        try:
            import pypdfium2 as pdfium
            doc = pdfium.PdfDocument(temp_path)
            t = ""
            for page in doc:
                t += page.get_textpage().get_text_range() + "\n"
            doc.close()
            print(f"  [5] pypdfium2: {len(t)} 字符")
        except Exception as e:
            print(f"  [5] pypdfium2: 失败 - {str(e)[:80]}")

        # 使用ResumeService测试
        print("\n使用ResumeService.extract_text():")
        service = ResumeService(supabase)
        text = await service.extract_text(temp_path)
        print(f"  结果: {len(text)} 字符")

        if text.strip():
            print(f"\n✅ 提取成功!")
            print(f"\n文本预览 (前300字符):")
            print("-" * 40)
            print(text[:300])
            print("-" * 40)
        else:
            print(f"\n❌ 提取失败!")

        # 清理
        if os.path.exists(temp_path):
            os.remove(temp_path)

    except Exception as e:
        print(f"错误: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
