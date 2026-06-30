# =============================================================================
# seed.ps1 — Seed all synthetic data into the database
#
# Runs all data generators in the correct dependency order:
#   1. Customers (CIF with PII)
#   2. Devices (device intelligence)
#   3. Merchants (merchant database)
#   4. Blacklists (IP and merchant blacklists)
#   5. Transactions (from IEEE-CIS / synthetic fallback)
#   6. Investigations (50 historical cases)
#   7. KYC PDFs (reportlab generated)
#   8. Compliance documents (ingest into vector store)
#
# Prerequisites:
#   - .venv must exist: python -m venv .venv
#   - Dependencies installed: .venv\Scripts\pip install -r backend\requirements.txt
#   - Core profile running: .\scripts\dev-core.ps1
#
# Usage: .\scripts\seed.ps1
# =============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════╗" -ForegroundColor Blue
Write-Host "║   Fraud Detection System — Data Seeder               ║" -ForegroundColor Blue
Write-Host "╚══════════════════════════════════════════════════════╝" -ForegroundColor Blue
Write-Host ""

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$Python = ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    Write-Host "❌ Virtual environment not found." -ForegroundColor Red
    Write-Host "   Run: python -m venv .venv" -ForegroundColor Gray
    Write-Host "   Then: .venv\Scripts\pip install -r backend\requirements.txt" -ForegroundColor Gray
    exit 1
}

Write-Host "Running seed_all.py..." -ForegroundColor Yellow
& $Python backend\app\scripts\seed_all.py

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Database seeded successfully." -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "❌ Seeding failed. Check logs above." -ForegroundColor Red
    exit 1
}
