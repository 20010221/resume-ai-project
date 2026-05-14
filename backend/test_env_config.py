"""
测试环境变量配置
"""
import os
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("环境变量配置测试")
print("=" * 60)

poppler_path = os.getenv("POPPLER_PATH", "")
tesseract_cmd = os.getenv("TESSERACT_CMD", "")
ocr_dpi = os.getenv("OCR_DPI", "300")
ocr_lang = os.getenv("OCR_LANG", "chi_sim+eng")

print(f"\nPOPPLER_PATH: {poppler_path}")
print(f"  存在: {os.path.exists(poppler_path) if poppler_path else '未配置'}")

print(f"\nTESSERACT_CMD: {tesseract_cmd}")
print(f"  存在: {os.path.exists(tesseract_cmd) if tesseract_cmd else '未配置'}")

print(f"\nOCR_DPI: {ocr_dpi}")
print(f"OCR_LANG: {ocr_lang}")

print("\n" + "=" * 60)
print("测试poppler")
print("=" * 60)

if poppler_path and os.path.exists(poppler_path):
    import subprocess
    pdfinfo_path = os.path.join(poppler_path, "pdfinfo.exe")
    if os.path.exists(pdfinfo_path):
        try:
            result = subprocess.run([pdfinfo_path, "-v"], capture_output=True, text=True)
            print(f"✅ pdfinfo可用: {result.stdout.split()[1] if result.stdout else '未知版本'}")
        except Exception as e:
            print(f"❌ pdfinfo执行失败: {str(e)}")
    else:
        print(f"❌ pdfinfo不存在: {pdfinfo_path}")
else:
    print("❌ POPPLER_PATH未配置或路径不存在")

print("\n" + "=" * 60)
print("测试tesseract")
print("=" * 60)

if tesseract_cmd and os.path.exists(tesseract_cmd):
    import subprocess
    try:
        result = subprocess.run([tesseract_cmd, "--version"], capture_output=True, text=True)
        print(f"✅ tesseract可用: {result.stdout.split()[1] if result.stdout else '未知版本'}")
        
        result = subprocess.run([tesseract_cmd, "--list-langs"], capture_output=True, text=True)
        langs = result.stdout.strip().split('\n')[1:] if result.stdout else []
        print(f"✅ 可用语言包: {', '.join(langs)}")
    except Exception as e:
        print(f"❌ tesseract执行失败: {str(e)}")
else:
    print("❌ TESSERACT_CMD未配置或路径不存在")
