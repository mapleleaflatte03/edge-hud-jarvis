# Edge HUD Jarvis - Quick Start Guide

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Edge HUD Jarvis - Quick Start Setup" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check Python version
Write-Host "[1/5] Checking Python version..." -ForegroundColor Yellow
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python not found. Please install Python 3.11+" -ForegroundColor Red
    exit 1
}
Write-Host "✓ $pythonVersion" -ForegroundColor Green
Write-Host ""

# Create virtual environment
Write-Host "[2/5] Creating virtual environment..." -ForegroundColor Yellow
if (Test-Path "venv") {
    Write-Host "✓ Virtual environment already exists" -ForegroundColor Green
} else {
    python -m venv venv
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓ Virtual environment created" -ForegroundColor Green
    } else {
        Write-Host "❌ Failed to create virtual environment" -ForegroundColor Red
        exit 1
    }
}
Write-Host ""

# Activate virtual environment
Write-Host "[3/5] Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1
Write-Host "✓ Virtual environment activated" -ForegroundColor Green
Write-Host ""

# Install dependencies
Write-Host "[4/5] Installing dependencies..." -ForegroundColor Yellow
Write-Host "This may take a few minutes..." -ForegroundColor Gray
pip install -r requirements.txt --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Dependencies installed" -ForegroundColor Green
} else {
    Write-Host "⚠ Some dependencies failed to install" -ForegroundColor Yellow
}
Write-Host ""

# Check DirectML
Write-Host "[5/5] Verifying DirectML availability..." -ForegroundColor Yellow
$directmlCheck = python -c "import onnxruntime as ort; providers = ort.get_available_providers(); print('DmlExecutionProvider' if 'DmlExecutionProvider' in providers else 'CPU only')" 2>&1
if ($directmlCheck -match "DmlExecutionProvider") {
    Write-Host "✓ DirectML is available" -ForegroundColor Green
} else {
    Write-Host "⚠ DirectML not available, will use CPU" -ForegroundColor Yellow
}
Write-Host ""

# Summary
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Export YOLO11 model:" -ForegroundColor White
Write-Host "     python scripts/export_yolo11.py" -ForegroundColor Gray
Write-Host ""
Write-Host "  2. Run inference:" -ForegroundColor White
Write-Host "     python scripts/infer_yolo11_directml.py" -ForegroundColor Gray
Write-Host ""
Write-Host "  3. Run benchmark:" -ForegroundColor White
Write-Host "     python scripts/bench.py" -ForegroundColor Gray
Write-Host ""
Write-Host "For more info, see README.md" -ForegroundColor White
Write-Host ""
