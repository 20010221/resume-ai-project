"""
直接测试OCR功能
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("直接测试OCR功能")
print("=" * 60)

pdf_path = r"d:\resume-ai-project\【AIGC艺术家_北京 6-10K】柴斌 25年应届生.pdf"

print(f"\nPDF文件: {pdf_path}")
print(f"存在: {os.path.exists(pdf_path)}")

try:
    from pdf2image import convert_from_path
    print("\n✅ pdf2image已导入")
    
    poppler_path = os.getenv("POPPLER_PATH", "")
    print(f"Poppler路径: {poppler_path}")
    
    dpi = int(os.getenv("OCR_DPI", "300"))
    print(f"DPI: {dpi}")
    
    print("\n开始转换PDF为图片...")
    if poppler_path:
        print(f"使用poppler路径: {poppler_path}")
        images = convert_from_path(pdf_path, dpi=dpi, poppler_path=poppler_path)
    else:
        print("使用系统PATH中的poppler")
        images = convert_from_path(pdf_path, dpi=dpi)
    
    print(f"✅ PDF转换成功，共{len(images)}页")
    
    print("\n测试Tesseract OCR...")
    import pytesseract
    
    tesseract_cmd = os.getenv("TESSERACT_CMD", "")
    if tesseract_cmd:
        print(f"使用Tesseract路径: {tesseract_cmd}")
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    
    ocr_lang = os.getenv("OCR_LANG", "chi_sim+eng")
    print(f"OCR语言: {ocr_lang}")
    
    print("\n开始OCR提取第1页...")
    page_text = pytesseract.image_to_string(images[0], lang=ocr_lang)
    
    print(f"✅ OCR提取成功，长度={len(page_text)}字符")
    print("\n文本预览 (前500字符):")
    print("-" * 40)
    print(page_text[:500])
    print("-" * 40)
    
except Exception as e:
    print(f"\n❌ 错误: {str(e)}")
    import traceback
    traceback.print_exc()
