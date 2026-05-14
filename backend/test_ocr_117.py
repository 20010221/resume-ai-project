import asyncio
import sys
import os
import logging
import tempfile

logging.basicConfig(level=logging.INFO)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import get_supabase

async def main():
    candidate_id = 117

    supabase = get_supabase()
    response = supabase.table("candidates").select("*").eq("id", candidate_id).execute()
    candidate = response.data[0]
    resume_path = candidate.get('resume_path')

    if resume_path.startswith("supabase://"):
        filename = resume_path.replace("supabase://", "")
    else:
        filename = resume_path

    file_content = supabase.storage.from_("resumes").download(filename)

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
        temp_file.write(file_content)
        temp_path = temp_file.name

    print(f"测试OCR提取候选人 {candidate_id} 的简历...")
    print(f"文件大小: {len(file_content)} bytes")

    try:
        from pdf2image import convert_from_path
        import pytesseract

        tesseract_cmd = os.getenv("TESSERACT_CMD", "")
        if tesseract_cmd and os.path.exists(tesseract_cmd):
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

        print(f"\n将PDF转换为图片...")
        images = convert_from_path(temp_path, dpi=200)
        print(f"共 {len(images)} 页")

        print(f"\n执行OCR识别...")
        text = ""
        for i, image in enumerate(images):
            print(f"  处理第 {i+1} 页...")
            page_text = pytesseract.image_to_string(image, lang='chi_sim+eng')
            if page_text:
                text += page_text + "\n"

        print(f"\nOCR提取结果: {len(text)} 字符")

        if text.strip():
            print(f"\n✅ OCR提取成功!")
            print(f"\n文本预览 (前800字符):")
            print("-" * 50)
            print(text[:800])
            print("-" * 50)
        else:
            print(f"\n❌ OCR提取失败!")

    except Exception as e:
        print(f"OCR错误: {str(e)}")
        import traceback
        traceback.print_exc()

    if os.path.exists(temp_path):
        os.remove(temp_path)

if __name__ == "__main__":
    asyncio.run(main())
