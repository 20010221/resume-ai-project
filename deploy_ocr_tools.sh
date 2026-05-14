#!/bin/bash
# 部署OCR工具脚本 - Linux服务器版本

set -e

echo "========================================"
echo "部署OCR工具"
echo "========================================"

# 检查工具包
if [ ! -f "ocr-tools.tar.gz" ]; then
    echo "❌ 错误: ocr-tools.tar.gz 不存在"
    echo "   请先上传工具包到当前目录"
    exit 1
fi

# 显示工具包信息
echo -e "\n工具包信息:"
ls -lh ocr-tools.tar.gz

# 解压
echo -e "\n解压工具包..."
tar -xzf ocr-tools.tar.gz

# 检查解压结果
if [ ! -d "ocr-tools" ]; then
    echo "❌ 错误: 解压失败"
    exit 1
fi

echo "✅ 解压完成"

# 显示目录结构
echo -e "\n目录结构:"
tree -L 2 ocr-tools 2>/dev/null || ls -la ocr-tools/

# 设置权限
echo -e "\n设置执行权限..."
chmod -R +x ocr-tools/poppler/bin/ 2>/dev/null || true
chmod -R +x ocr-tools/tesseract/bin/ 2>/dev/null || true
echo "✅ 权限设置完成"

# 获取当前目录
CURRENT_DIR=$(pwd)

# 更新.env文件
echo -e "\n配置环境变量..."
ENV_FILE="backend/.env"

if [ -f "$ENV_FILE" ]; then
    # 备份原文件
    cp "$ENV_FILE" "${ENV_FILE}.backup.$(date +%Y%m%d_%H%M%S)"
    echo "✅ 已备份原.env文件"
    
    # 检查是否已有OCR配置
    if grep -q "POPPLER_PATH" "$ENV_FILE"; then
        echo "更新现有OCR配置..."
        sed -i "s|POPPLER_PATH=.*|POPPLER_PATH=${CURRENT_DIR}/ocr-tools/poppler/bin|g" "$ENV_FILE"
        sed -i "s|TESSERACT_CMD=.*|TESSERACT_CMD=${CURRENT_DIR}/ocr-tools/tesseract/bin/tesseract|g" "$ENV_FILE"
    else
        echo "添加OCR配置..."
        cat >> "$ENV_FILE" << EOF

# =============================================
# OCR配置（本地工具）
# =============================================
POPPLER_PATH=${CURRENT_DIR}/ocr-tools/poppler/bin
TESSERACT_CMD=${CURRENT_DIR}/ocr-tools/tesseract/bin/tesseract
OCR_DPI=400
OCR_LANG=chi_sim+eng
EOF
    fi
    echo "✅ 环境变量配置完成"
else
    echo "❌ 错误: $ENV_FILE 不存在"
    echo "   请确保在项目根目录运行此脚本"
    exit 1
fi

# 验证工具
echo -e "\n========================================"
echo "验证工具"
echo "========================================"

# 验证poppler
echo -e "\n验证poppler..."
if [ -f "ocr-tools/poppler/bin/pdfinfo" ]; then
    if ocr-tools/poppler/bin/pdfinfo -v 2>/dev/null; then
        echo "✅ poppler可用"
    else
        echo "❌ poppler无法执行"
        echo "   可能原因："
        echo "   1. 缺少系统库（libpng, libjpeg等）"
        echo "   2. 二进制文件不兼容（Windows vs Linux）"
        echo "   "
        echo "   解决方法："
        echo "   Ubuntu: sudo apt-get install -y libpng16-16 libjpeg62-turbo libtiff5"
        echo "   CentOS: sudo yum install -y libpng libjpeg-turbo libtiff"
    fi
else
    echo "❌ pdfinfo不存在"
fi

# 验证tesseract
echo -e "\n验证tesseract..."
if [ -f "ocr-tools/tesseract/bin/tesseract" ]; then
    if ocr-tools/tesseract/bin/tesseract --version 2>/dev/null; then
        echo "✅ tesseract可用"
        
        # 检查语言包
        echo -e "\n检查语言包..."
        if ocr-tools/tesseract/bin/tesseract --list-langs 2>/dev/null | grep -q "chi_sim"; then
            echo "✅ 中文语言包已安装"
        else
            echo "❌ 中文语言包未安装"
        fi
        
        if ocr-tools/tesseract/bin/tesseract --list-langs 2>/dev/null | grep -q "eng"; then
            echo "✅ 英文语言包已安装"
        else
            echo "❌ 英文语言包未安装"
        fi
    else
        echo "❌ tesseract无法执行"
        echo "   可能原因："
        echo "   1. 缺少系统库"
        echo "   2. 二进制文件不兼容（Windows vs Linux）"
    fi
else
    echo "❌ tesseract不存在"
fi

# 运行Python验证脚本
echo -e "\n========================================"
echo "Python验证"
echo "========================================"

if [ -f "backend/verify_ocr_tools.py" ]; then
    if command -v python3 &> /dev/null; then
        python3 backend/verify_ocr_tools.py
    elif command -v python &> /dev/null; then
        python backend/verify_ocr_tools.py
    else
        echo "❌ Python未安装"
    fi
else
    echo "⚠️  验证脚本不存在，跳过"
fi

# 完成
echo -e "\n========================================"
echo "部署完成"
echo "========================================"
echo "工具目录: ${CURRENT_DIR}/ocr-tools"
echo "配置文件: ${ENV_FILE}"
echo ""
echo "下一步:"
echo "  1. 重启后端服务"
echo "  2. 测试PDF简历提取功能"
echo "  3. 检查日志确认OCR工作正常"
echo ""
echo "如果工具无法执行，请考虑使用系统安装方式："
echo "  Ubuntu: sudo apt-get install -y poppler-utils tesseract-ocr tesseract-ocr-chi-sim"
echo "  CentOS: sudo yum install -y poppler-utils tesseract tesseract-langpack-chi_sim"
