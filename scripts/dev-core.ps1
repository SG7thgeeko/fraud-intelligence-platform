# =============================================================================
# dev-core.ps1 — Start core development infrastructure
#
# Starts: PostgreSQL + Redis + RabbitMQ
# Use for: API development, auth, transactions, audit, general backend work
# Memory: ~1.2 GB Docker overhead
#
# Usage: .\scripts\dev-core.ps1
# =============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   Fraud Detection System — Core Profile              ║" -ForegroundColor Cyan
Write-Host "║   Starting: PostgreSQL · Redis · RabbitMQ            ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

# Navigate to project root (parent of scripts/)
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

# Check .env exists
if (-not (Test-Path ".env")) {
    Write-Host "[WARN] .env not found. Copying from .env.example..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "[WARN] Please edit .env with your passwords before continuing." -ForegroundColor Yellow
}

# Start core profile
docker compose --profile core up -d

Write-Host ""
Write-Host "✅ Core infrastructure started." -ForegroundColor Green
Write-Host ""
Write-Host "  PostgreSQL     → localhost:5432" -ForegroundColor White
Write-Host "  Redis          → localhost:6379" -ForegroundColor White
Write-Host "  RabbitMQ AMQP  → localhost:5672" -ForegroundColor White
Write-Host "  RabbitMQ UI    → http://localhost:15672 (fraud_user / see .env)" -ForegroundColor White
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  Start FastAPI:  cd backend; ..\.venv\Scripts\uvicorn.exe app.gateway.main:app --reload --port 8000" -ForegroundColor Gray
Write-Host "  Start Angular:  cd frontend; npm start" -ForegroundColor Gray
Write-Host ""
