"""
测试PDF的OCR提取
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_ocr(pdf_path: str):
    print("=" * 60)
    print("PDF OCR提取测试")
    print("=" * 60)
    
    if not os.path.exists(pdf_path):
        print(f"❌ 错误: 文件不存在 - {pdf_path}")
        return
    
    print(f"\n📄 文件: {pdf_path}")
    print(f"📊 文件大小: {os.path.getsize(pdf_path)} bytes")
    
    print("\n检查OCR依赖:")
    try:
        from pdf2image import convert_from_path
        print("  ✅ pdf2image: 已安装")
    except ImportError:
        print("  ❌ pdf2image: 未安装")
        return
    
    try:
        import pytesseract
        print("  ✅ pytesseract: 已安装")
        
        tesseract_cmd = os.getenv("TESSERACT_CMD", "")
        if tesseract_cmd and os.path.exists(tesseract_cmd):
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
            print(f"  ✅ Tesseract路径: {tesseract_cmd}")
        else:
            print("  ⚠️ Tesseract路径未配置，尝试使用默认路径")
    except ImportError:
        print("  ❌ pytesseract: 未安装")
        return
    
    print("\n开始OCR提取...")
    print("-" * 60)
    
    try:
        from pdf2image import convert_from_path
        import pytesseract
        
        dpi = 300
        print(f"使用DPI: {dpi}")
        print(f"语言: chi_sim+eng (中文+英文)")
        
        images = convert_from_path(pdf_path, dpi=dpi)
        print(f"\n转换成功，共 {len(images)} 页")
        
        all_text = []
        for i, image in enumerate(images):
            print(f"\n处理第 {i+1} 页...")
            try:
                page_text = pytesseract.image_to_string(image, lang='chi_sim+eng')
                if page_text and page_text.strip():
                    all_text.append(page_text)
                    print(f"  ✅ 提取 {len(page_text)} 字符")
                    print(f"  预览: {page_text[:100]}")
                else:
                    print(f"  ❌ 该页无文本")
            except Exception as e:
                print(f"  ❌ 失败: {str(e)}")
        
        print("\n" + "=" * 60)
        print("OCR提取结果汇总")
        print("=" * 60)
        
        full_text = "\n".join(all_text)
        print(f"\n总字符数: {len(full_text)}")
        
        if full_text.strip():
            print("\n✅ OCR提取成功!")
            print("\n完整文本预览 (前1000字符):")
            print("-" * 40)
            print(full_text[:1000])
            print("-" * 40)
        else:
            print("\n❌ OCR提取失败，未获取到任何文本")
            
    except Exception as e:
        print(f"\n❌ OCR提取失败: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python test_ocr.py <pdf文件路径>")
        print("示例: python test_ocr.py resume.pdf")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    test_ocr(pdf_path)
