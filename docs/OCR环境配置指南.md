# OCR环境配置指南

## 概述

本指南帮助您配置OCR（光学字符识别）环境，以正确解析使用特殊字体或图形化排版的PDF简历。

## 为什么需要OCR？

某些PDF简历使用以下技术导致常规文本提取失败：
- **嵌入式字体**：字体被嵌入PDF，字符映射到自定义编码
- **图形化排版**：文字被转换为矢量图形或位图
- **扫描件**：PDF是扫描的图片
- **特殊编码**：非标准的字符编码方式

对于这些PDF，需要使用OCR技术来识别和提取文本。

## 系统要求

### 必需组件
1. **poppler-utils** - PDF处理工具包
2. **Tesseract OCR** - 光学字符识别引擎
3. **中文语言包** - chi_sim（简体中文）

### Python依赖（已安装）
- pdf2image
- pytesseract

## Windows系统配置

### 1. 安装poppler

#### 方法A：使用conda（推荐）
```bash
conda install -c conda-forge poppler
```

#### 方法B：手动安装
1. 从GitHub下载最新版本：
   https://github.com/oschwartz10612/poppler-windows/releases

2. 解压到某个目录，例如：
   ```
   C:\Program Files\poppler
   ```

3. 将bin目录添加到系统PATH环境变量：
   ```
   C:\Program Files\poppler\Library\bin
   ```

4. 或者在`.env`文件中配置：
   ```
   POPPLER_PATH=C:\Program Files\poppler\Library\bin
   ```

### 2. 安装Tesseract OCR

1. 下载安装包：
   https://github.com/UB-Mannheim/tesseract/wiki

2. 运行安装程序，选择以下组件：
   - Tesseract OCR核心
   - 中文语言包（chi_sim）
   - 英文语言包（eng）

3. 默认安装路径：
   ```
   C:\Program Files\Tesseract-OCR
   ```

4. 在`.env`文件中配置：
   ```
   TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
   ```

### 3. 验证安装

打开命令提示符，运行：

```bash
# 验证poppler
pdfinfo -v

# 验证tesseract
tesseract --version

# 检查语言包
tesseract --list-langs
```

应该看到输出中包含：
- `chi_sim`（简体中文）
- `eng`（英文）

## Linux系统配置

### Ubuntu/Debian

```bash
# 安装poppler
sudo apt-get update
sudo apt-get install poppler-utils

# 安装Tesseract OCR和语言包
sudo apt-get install tesseract-ocr
sudo apt-get install tesseract-ocr-chi-sim
sudo apt-get install tesseract-ocr-eng

# 验证安装
pdfinfo -v
tesseract --version
tesseract --list-langs
```

### CentOS/RHEL

```bash
# 安装poppler
sudo yum install poppler-utils

# 安装Tesseract OCR
sudo yum install tesseract

# 安装语言包
sudo yum install tesseract-langpack-chi_sim
sudo yum install tesseract-langpack-eng

# 验证安装
pdfinfo -v
tesseract --version
tesseract --list-langs
```

### macOS

```bash
# 使用Homebrew安装
brew install poppler
brew install tesseract
brew install tesseract-lang

# 验证安装
pdfinfo -v
tesseract --version
tesseract --list-langs
```

## 环境变量配置

在项目根目录的`.env`文件中添加以下配置：

```bash
# OCR配置
POPPLER_PATH=C:\Program Files\poppler\Library\bin  # Windows
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe  # Windows
OCR_DPI=300  # OCR分辨率，默认300
OCR_LANG=chi_sim+eng  # OCR语言，默认中文+英文
```

### Linux/macOS配置示例

```bash
# OCR配置
POPPLER_PATH=/usr/bin  # 通常不需要配置，已在PATH中
TESSERACT_CMD=/usr/bin/tesseract  # 通常不需要配置
OCR_DPI=300
OCR_LANG=chi_sim+eng
```

## 性能优化

### 1. 调整DPI

DPI（每英寸点数）影响OCR质量和速度：
- **低DPI（150-200）**：速度快，但识别率低
- **中DPI（300）**：平衡质量和速度（推荐）
- **高DPI（400-600）**：识别率高，但速度慢

在`.env`中配置：
```bash
OCR_DPI=300
```

### 2. 语言包选择

根据简历语言选择合适的语言包：
- **中文简历**：`OCR_LANG=chi_sim`
- **英文简历**：`OCR_LANG=eng`
- **中英混合**：`OCR_LANG=chi_sim+eng`（推荐）

### 3. 批量处理

对于大量PDF处理，建议：
- 使用队列异步处理
- 设置合理的超时时间
- 监控系统资源使用

## 故障排查

### 问题1：Poppler未找到

**错误信息**：
```
PDFInfoNotInstalledError: Unable to get page count. Is poppler installed and in PATH?
```

**解决方案**：
1. 确认poppler已安装
2. 检查PATH环境变量
3. 配置`POPPLER_PATH`环境变量

### 问题2：Tesseract未找到

**错误信息**：
```
TesseractNotFoundError: tesseract is not installed or it's not in your PATH
```

**解决方案**：
1. 确认Tesseract已安装
2. 检查PATH环境变量
3. 配置`TESSERACT_CMD`环境变量

### 问题3：语言包缺失

**错误信息**：
```
TesseractError: Failed loading language 'chi_sim'
```

**解决方案**：
1. 重新安装Tesseract，选择中文语言包
2. 或单独安装语言包：
   ```bash
   # Ubuntu/Debian
   sudo apt-get install tesseract-ocr-chi-sim
   
   # Windows: 重新运行安装程序，选择语言包
   ```

### 问题4：OCR提取结果为空

**可能原因**：
- PDF质量太差（模糊、低分辨率）
- DPI设置过低
- 语言包不匹配

**解决方案**：
1. 提高DPI：`OCR_DPI=400`
2. 确认语言包正确
3. 尝试预处理PDF（提高对比度、去噪）

### 问题5：OCR速度太慢

**解决方案**：
1. 降低DPI：`OCR_DPI=200`
2. 使用更少的语言包：`OCR_LANG=chi_sim`
3. 考虑使用GPU加速（需要编译支持）

## 测试OCR功能

使用提供的测试脚本验证OCR配置：

```bash
cd d:\resume-ai-project\backend

# 测试OCR提取
python test_ocr.py "path/to/your/resume.pdf"

# 诊断PDF提取
python diagnose_pdf_simple.py "path/to/your/resume.pdf"
```

## 最佳实践

### 1. PDF质量要求
- 推荐使用文本格式的PDF
- 避免扫描件（除非必需）
- 确保PDF清晰、无水印

### 2. 用户指导
在上传简历时提示用户：
- 优先上传Word文档
- PDF应为文本格式，非扫描图片
- 如遇解析问题，联系管理员

### 3. 系统监控
- 记录OCR使用频率
- 监控OCR成功率
- 分析失败原因

### 4. 备选方案
对于无法解析的PDF：
- 提示用户重新上传
- 提供手动录入选项
- 联系候选人获取其他格式简历

## 相关文档

- [PDF简历解析问题分析报告](./pdf-resume-parsing-analysis.md)
- [Tesseract OCR官方文档](https://github.com/tesseract-ocr/tesseract)
- [poppler项目主页](https://poppler.freedesktop.org/)

## 技术支持

如遇到问题，请：
1. 查看本文档的故障排查部分
2. 检查系统日志：`logs/app.log`
3. 运行诊断脚本获取详细信息
4. 联系技术支持团队
