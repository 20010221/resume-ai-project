# OCR Tools Package

## Contents

- poppler: PDF tools (pdfinfo, pdftoppm, pdftotext, etc.)
- tesseract: OCR engine
- Language data: chi_sim (Chinese), eng (English)

## Usage

### Linux Server Deployment

1. Extract:
   tar -xzf ocr-tools.tar.gz

2. Set permissions:
   chmod -R +x ocr-tools/poppler/bin/
   chmod -R +x ocr-tools/tesseract/bin/

3. Configure environment variables (in .env):
   POPPLER_PATH=/path/to/ocr-tools/poppler/bin
   TESSERACT_CMD=/path/to/ocr-tools/tesseract/bin/tesseract
   OCR_DPI=400
   OCR_LANG=chi_sim+eng

4. Or use config script:
   source ocr-tools/config.sh

## Notes

WARNING: Windows binaries may not work on Linux!

Recommendations:
- Install using system package manager on Linux (recommended)
- Or download Linux prebuilt binaries
- Or compile from source on Linux

## Verification

Run verification script:
python backend/verify_ocr_tools.py
