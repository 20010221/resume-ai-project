#!/bin/bash
# OCR Tools Configuration

OCR_TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export POPPLER_PATH="${OCR_TOOLS_DIR}/poppler/bin"
export TESSERACT_CMD="${OCR_TOOLS_DIR}/tesseract/bin/tesseract"
export OCR_DPI=400
export OCR_LANG=chi_sim+eng

echo "OCR Tools Configuration:"
echo "  POPPLER_PATH: ${POPPLER_PATH}"
echo "  TESSERACT_CMD: ${TESSERACT_CMD}"
