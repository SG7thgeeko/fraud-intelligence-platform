# =============================================================================
# dev-full.ps1 — Start full integration environment
#
# Starts: ALL services (PostgreSQL, Redis, RabbitMQ, Ollama)
# Use for: End-to-end testing, demos, video recording
# Memory: ~12–13 GB (everything including Ollama Qwen 7B)
#
# Requires 16 GB RAM + WSL2 configured with 8 GB limit.
# Ensure idle Windows RAM is ≤ 4 GB before running.
#
# Usage: .\scripts\dev-full.ps1
# =============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║   Fraud Detection System — Full Integration          ║" -ForegroundColor Green
Write-Host "║   Starting: ALL Services                             ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host ""
Write-Host "⚠️  This profile uses ~12–13 GB RAM." -ForegroundColor Yellow
Write-Host "   Ensure Chrome, VS Code, and other apps are minimised." -ForegroundColor Yellow
Write-Host ""

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

docker compose --profile full up -d

# Pull Ollama model
Write-Host "Waiting for Ollama to initialise..." -ForegroundColor Yellow
Start-Sleep -Seconds 8

$LlmConfig = Get-Content "config\llm.yaml" | Select-String "model:" | Select-Object -First 1
$ModelName = ($LlmConfig -replace ".*model:\s*", "").Trim()
if (-not $ModelName) { $ModelName = "qwen2.5:7b-instruct-q4_K_M" }

docker exec fraud_ollama ollama pull $ModelName

Write-Host ""
Write-Host "✅ Full environment started." -ForegroundColor Green
Write-Host ""
Write-Host "  PostgreSQL   → localhost:5432" -ForegroundColor White
Write-Host "  Redis        → localhost:6379" -ForegroundColor White
Write-Host "  RabbitMQ     → localhost:5672 | UI: http://localhost:15672" -ForegroundColor White
Write-Host "  Ollama       → http://localhost:11434 (model: $ModelName)" -ForegroundColor White
Write-Host ""
Write-Host "Start application servers:" -ForegroundColor Yellow
Write-Host "  FastAPI:  cd backend; ..\.venv\Scripts\uvicorn.exe app.gateway.main:app --reload" -ForegroundColor Gray
Write-Host "  Angular:  cd frontend; npm start" -ForegroundColor Gray
Write-Host ""
