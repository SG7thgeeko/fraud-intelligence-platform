# =============================================================================
# train.ps1 — Train and register all ML models
#
# Trains: Random Forest v1, XGBoost v2, LightGBM v3
# Saves:  models/fraud_rf_v1.joblib, fraud_xgb_v2.joblib, fraud_lgbm_v3.joblib
# Updates: models/registry.json with training metrics
#
# Prerequisites:
#   - Database seeded (run .\scripts\seed.ps1 first)
#   - Core profile running (.\scripts\dev-core.ps1)
#
# Usage: .\scripts\train.ps1
# Usage (specific model): .\scripts\train.ps1 -Model rf
# =============================================================================

param(
    [string]$Model = "all"    # all | rf | xgb | lgbm
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════╗" -ForegroundColor Yellow
Write-Host "║   Fraud Detection System — ML Training               ║" -ForegroundColor Yellow
Write-Host "║   Model: $Model$((' ' * (43 - $Model.Length)))║" -ForegroundColor Yellow
Write-Host "╚══════════════════════════════════════════════════════╝" -ForegroundColor Yellow
Write-Host ""

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Python = ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "❌ Virtual environment not found." -ForegroundColor Red
    exit 1
}

Write-Host "Starting training pipeline..." -ForegroundColor Yellow
& $Python backend\app\fraud_engine\ml\trainer.py --model $Model

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Model training complete." -ForegroundColor Green
    Write-Host "   Registry updated: models/registry.json" -ForegroundColor Gray
    Write-Host "   Metrics logged to: logs/ml/" -ForegroundColor Gray
} else {
    Write-Host ""
    Write-Host "❌ Training failed. Check logs above." -ForegroundColor Red
    exit 1
}
