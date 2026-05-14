#!/usr/bin/env pwsh
# OCR Tools Packaging Script

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Packaging OCR Tools" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$scoopRoot = "$env:USERPROFILE\scoop"
$outputDir = "ocr-tools"
$archiveName = "ocr-tools.tar.gz"

if (-not (Test-Path $scoopRoot)) {
    Write-Host "ERROR: Scoop not found at $scoopRoot" -ForegroundColor Red
    exit 1
}

Write-Host "`nCreating output directory..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null
New-Item -ItemType Directory -Force -Path "$outputDir\poppler\bin" | Out-Null
New-Item -ItemType Directory -Force -Path "$outputDir\tesseract\bin" | Out-Null
New-Item -ItemType Directory -Force -Path "$outputDir\tesseract\tessdata" | Out-Null

Write-Host "`nCopying poppler..." -ForegroundColor Yellow
$popplerSource = "$scoopRoot\apps\poppler\current"
if (Test-Path $popplerSource) {
    Copy-Item "$popplerSource\bin\*" "$outputDir\poppler\bin\" -Recurse -Force
    if (Test-Path "$popplerSource\lib") {
        Copy-Item "$popplerSource\lib" "$outputDir\poppler\" -Recurse -Force
    }
    if (Test-Path "$popplerSource\share") {
        Copy-Item "$popplerSource\share" "$outputDir\poppler\" -Recurse -Force
    }
    Write-Host "  [OK] poppler copied" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] poppler not found: $popplerSource" -ForegroundColor Red
    exit 1
}

Write-Host "`nCopying tesseract..." -ForegroundColor Yellow
$tesseractSource = "$scoopRoot\apps\tesseract\current"
if (Test-Path $tesseractSource) {
    Copy-Item "$tesseractSource\*.exe" "$outputDir\tesseract\bin\" -Recurse -Force
    if (Test-Path "$tesseractSource\lib") {
        Copy-Item "$tesseractSource\lib" "$outputDir\tesseract\" -Recurse -Force
    }
    Write-Host "  [OK] tesseract copied" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] tesseract not found: $tesseractSource" -ForegroundColor Red
    exit 1
}

Write-Host "`nCopying language data..." -ForegroundColor Yellow
$tessdataSource = "$scoopRoot\persist\tesseract\tessdata"
if (Test-Path $tessdataSource) {
    Copy-Item "$tessdataSource\*.traineddata" "$outputDir\tesseract\tessdata\" -Force
    $langCount = (Get-ChildItem "$outputDir\tesseract\tessdata\*.traineddata").Count
    Write-Host "  [OK] Language data copied ($langCount files)" -ForegroundColor Green
} else {
    Write-Host "  [FAIL] Language data not found: $tessdataSource" -ForegroundColor Red
    exit 1
}

Write-Host "`nCreating config file..." -ForegroundColor Yellow
$configContent = @'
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
'@
Set-Content -Path "$outputDir\config.sh" -Value $configContent -Encoding UTF8
Write-Host "  [OK] Config file created" -ForegroundColor Green

Write-Host "`nCreating README..." -ForegroundColor Yellow
$readmeContent = @'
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
'@
Set-Content -Path "$outputDir\README.md" -Value $readmeContent -Encoding UTF8
Write-Host "  [OK] README created" -ForegroundColor Green

Write-Host "`nPackaging..." -ForegroundColor Yellow
tar -czf $archiveName $outputDir

$archiveSize = (Get-Item $archiveName).Length / 1MB
Write-Host "`n========================================" -ForegroundColor Green
Write-Host "Packaging Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "File: $archiveName" -ForegroundColor White
Write-Host "Size: $([math]::Round($archiveSize, 2)) MB" -ForegroundColor White
Write-Host "`nContents:" -ForegroundColor Cyan
Write-Host "  - poppler tools" -ForegroundColor White
Write-Host "  - tesseract OCR engine" -ForegroundColor White
Write-Host "  - $langCount language data files" -ForegroundColor White
Write-Host "`nWARNING: Windows tools may not work on Linux!" -ForegroundColor Yellow
Write-Host "   Recommended: Use system installation on Linux server" -ForegroundColor Yellow
Write-Host "`nNext steps:" -ForegroundColor Cyan
Write-Host "  1. Upload: scp $archiveName user@server:/path/to/project/" -ForegroundColor White
Write-Host "  2. Extract: tar -xzf $archiveName" -ForegroundColor White
Write-Host "  3. Configure environment variables" -ForegroundColor White
