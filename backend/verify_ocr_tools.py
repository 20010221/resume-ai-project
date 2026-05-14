#!/usr/bin/env python3
"""
验证OCR工具是否正确安装
"""
import os
import sys
import subprocess
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("OCR工具验证")
print("=" * 60)

# 检查工具目录
tools_dir = Path(__file__).parent.parent / "ocr-tools"
print(f"\n工具目录: {tools_dir}")
print(f"存在: {tools_dir.exists()}")

if tools_dir.exists():
    print("\n目录结构:")
    file_count = 0
    total_size = 0
    for item in tools_dir.rglob("*"):
        if item.is_file():
            file_count += 1
            size = item.stat().st_size
            total_size += size
            if file_count <= 20:  # 只显示前20个文件
                print(f"  {item.relative_to(tools_dir)}: {size:,} bytes")
    if file_count > 20:
        print(f"  ... 还有 {file_count - 20} 个文件")
    print(f"\n总计: {file_count} 个文件, {total_size / 1024 / 1024:.2f} MB")

# 检查环境变量
print("\n" + "=" * 60)
print("环境变量配置")
print("=" * 60)

poppler_path = os.getenv("POPPLER_PATH", "")
tesseract_cmd = os.getenv("TESSERACT_CMD", "")
ocr_dpi = os.getenv("OCR_DPI", "400")
ocr_lang = os.getenv("OCR_LANG", "chi_sim+eng")

print(f"\nPOPPLER_PATH: {poppler_path or '未设置（使用系统PATH）'}")
print(f"TESSERACT_CMD: {tesseract_cmd or '未设置（使用系统PATH）'}")
print(f"OCR_DPI: {ocr_dpi}")
print(f"OCR_LANG: {ocr_lang}")

# 测试poppler
print("\n" + "=" * 60)
print("测试poppler")
print("=" * 60)

try:
    if poppler_path:
        pdfinfo = os.path.join(poppler_path, "pdfinfo")
        if sys.platform == "win32" and not pdfinfo.endswith(".exe"):
            pdfinfo += ".exe"
    else:
        pdfinfo = "pdfinfo"
    
    if os.path.exists(pdfinfo) or not poppler_path:
        print(f"\n尝试执行: {pdfinfo}")
        result = subprocess.run([pdfinfo, "-v"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✅ pdfinfo可执行")
            version_info = result.stderr.split('\n')[0] if result.stderr else '未知版本'
            print(f"版本信息: {version_info}")
        else:
            print(f"❌ pdfinfo执行失败")
            print(f"错误: {result.stderr}")
    else:
        print(f"❌ pdfinfo不存在: {pdfinfo}")
except FileNotFoundError:
    print(f"❌ 找不到pdfinfo命令")
    print("   请检查POPPLER_PATH配置或安装poppler-utils")
except subprocess.TimeoutExpired:
    print(f"❌ pdfinfo执行超时")
except Exception as e:
    print(f"❌ 错误: {str(e)}")

# 测试tesseract
print("\n" + "=" * 60)
print("测试tesseract")
print("=" * 60)

try:
    if tesseract_cmd:
        tesseract = tesseract_cmd
        if sys.platform == "win32" and not tesseract.endswith(".exe"):
            tesseract += ".exe"
    else:
        tesseract = "tesseract"
    
    if os.path.exists(tesseract) or not tesseract_cmd:
        print(f"\n尝试执行: {tesseract}")
        result = subprocess.run([tesseract, "--version"], capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            print("✅ tesseract可执行")
            version_info = result.stdout.split('\n')[0] if result.stdout else '未知版本'
            print(f"版本信息: {version_info}")
            
            # 检查语言包
            print("\n检查语言包...")
            result = subprocess.run([tesseract, "--list-langs"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                langs = result.stdout.strip().split('\n')[1:]
                print(f"可用语言包: {', '.join(langs)}")
                
                # 检查必需的语言包
                required_langs = ['chi_sim', 'eng']
                print("\n必需语言包检查:")
                for lang in required_langs:
                    if lang in langs:
                        print(f"  ✅ {lang}: 已安装")
                    else:
                        print(f"  ❌ {lang}: 未安装")
        else:
            print(f"❌ tesseract执行失败")
            print(f"错误: {result.stderr}")
    else:
        print(f"❌ tesseract不存在: {tesseract}")
except FileNotFoundError:
    print(f"❌ 找不到tesseract命令")
    print("   请检查TESSERACT_CMD配置或安装tesseract-ocr")
except subprocess.TimeoutExpired:
    print(f"❌ tesseract执行超时")
except Exception as e:
    print(f"❌ 错误: {str(e)}")

# 测试OCR功能
print("\n" + "=" * 60)
print("测试OCR功能")
print("=" * 60)

try:
    from pdf2image import convert_from_path
    print("✅ pdf2image库导入成功")
except ImportError as e:
    print(f"❌ pdf2image库导入失败: {str(e)}")
    print("   请安装: pip install pdf2image")

try:
    import pytesseract
    print("✅ pytesseract库导入成功")
    
    # 配置tesseract
    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    
    print("\n✅ OCR功能可用")
except ImportError as e:
    print(f"❌ pytesseract库导入失败: {str(e)}")
    print("   请安装: pip install pytesseract")
except Exception as e:
    print(f"❌ 错误: {str(e)}")

# 总结
print("\n" + "=" * 60)
print("验证总结")
print("=" * 60)

checks = []

# 检查poppler
try:
    if poppler_path:
        pdfinfo = os.path.join(poppler_path, "pdfinfo")
        if sys.platform == "win32" and not pdfinfo.endswith(".exe"):
            pdfinfo += ".exe"
    else:
        pdfinfo = "pdfinfo"
    result = subprocess.run([pdfinfo, "-v"], capture_output=True, timeout=5)
    checks.append(("poppler", result.returncode == 0))
except:
    checks.append(("poppler", False))

# 检查tesseract
try:
    if tesseract_cmd:
        tesseract = tesseract_cmd
        if sys.platform == "win32" and not tesseract.endswith(".exe"):
            tesseract += ".exe"
    else:
        tesseract = "tesseract"
    result = subprocess.run([tesseract, "--version"], capture_output=True, timeout=5)
    checks.append(("tesseract", result.returncode == 0))
except:
    checks.append(("tesseract", False))

# 检查Python库
try:
    from pdf2image import convert_from_path
    import pytesseract
    checks.append(("Python库", True))
except:
    checks.append(("Python库", False))

print()
for name, status in checks:
    status_str = "✅" if status else "❌"
    print(f"{status_str} {name}")

all_passed = all(status for _, status in checks)
print()
if all_passed:
    print("🎉 所有检查通过！OCR功能已正确配置。")
else:
    print("⚠️  部分检查未通过，请根据上述提示进行修复。")

print("\n" + "=" * 60)
