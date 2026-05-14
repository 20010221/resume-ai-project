"""
从Supabase下载简历并测试PDF提取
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

async def test_candidate_resume(candidate_id: int):
    print("=" * 60)
    print(f"测试候选人 {candidate_id} 的简历提取")
    print("=" * 60)

    supabase = get_supabase()

    # 获取候选人信息
    response = supabase.table("candidates").select("*").eq("id", candidate_id).execute()
    if not response.data:
        print(f"❌ 候选人 {candidate_id} 不存在")
        return

    candidate = response.data[0]
    print(f"\n候选人信息:")
    print(f"  姓名: {candidate.get('name')}")
    print(f"  邮箱: {candidate.get('email')}")
    print(f"  状态: {candidate.get('status')}")
    print(f"  分数: {candidate.get('score')}")
    print(f"  简历路径: {candidate.get('resume_path')}")

    resume_path = candidate.get('resume_path')
    if not resume_path:
        print("\n❌ 该候选人没有简历文件")
        return

    # 下载简历
    print(f"\n正在从Supabase下载简历...")

    try:
        # 如果是Supabase路径，提取文件名
        if resume_path.startswith("supabase://"):
            filename = resume_path.replace("supabase://", "")
        elif resume_path.startswith("http"):
            # 如果是URL，提取文件名
            filename = resume_path.split("/")[-1].split("?")[0]
        else:
            filename = resume_path

        print(f"  文件名: {filename}")

        # 下载文件
        file_content = supabase.storage.from_("resumes").download(filename)

        # 保存到临时文件
        file_extension = os.path.splitext(filename)[1].lower()
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as temp_file:
            temp_file.write(file_content)
            temp_path = temp_file.name

        print(f"  ✅ 下载成功，保存到: {temp_path}")
        print(f"  文件大小: {len(file_content)} bytes")

        # 测试提取
        print(f"\n正在测试PDF提取...")

        service = ResumeService(supabase)
        text = await service.extract_text(temp_path)

        print(f"\n提取结果:")
        print(f"  文本长度: {len(text)} 字符")

        if text.strip():
            print(f"\n✅ 提取成功!")
            print(f"\n文本预览 (前500字符):")
            print("-" * 40)
            print(text[:500])
            print("-" * 40)
        else:
            print(f"\n❌ 提取失败 - 未获取到任何文本")

            # 尝试各个方法
            print(f"\n尝试各个提取方法:")

            # pdfplumber
            try:
                import pdfplumber
                with pdfplumber.open(temp_path) as pdf:
                    t = ""
                    for page in pdf.pages:
                        pt = page.extract_text()
                        if pt:
                            t += pt + "\n"
                print(f"  pdfplumber: {len(t)} 字符")
            except Exception as e:
                print(f"  pdfplumber: 失败 - {str(e)[:50]}")

            # PyMuPDF
            try:
                import fitz
                doc = fitz.open(temp_path)
                t = ""
                for page in doc:
                    t += page.get_text() + "\n"
                doc.close()
                print(f"  PyMuPDF: {len(t)} 字符")
            except Exception as e:
                print(f"  PyMuPDF: 失败 - {str(e)[:50]}")

            # pypdfium2
            try:
                import pypdfium2 as pdfium
                doc = pdfium.PdfDocument(temp_path)
                t = ""
                for page in doc:
                    t += page.get_textpage().get_text_range() + "\n"
                doc.close()
                print(f"  pypdfium2: {len(t)} 字符")
            except Exception as e:
                print(f"  pypdfium2: 失败 - {str(e)[:50]}")

        # 清理临时文件
        if os.path.exists(temp_path):
            os.remove(temp_path)

    except Exception as e:
        print(f"❌ 下载或提取失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python test_supabase_resume.py <候选人ID>")
        print("示例: python test_supabase_resume.py 1")
        sys.exit(1)

    candidate_id = int(sys.argv[1])
    asyncio.run(test_candidate_resume(candidate_id))
