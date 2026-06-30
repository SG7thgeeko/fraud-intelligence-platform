# =============================================================================
# dev-ai.ps1 — Start AI/RAG development profile
#
# Starts: PostgreSQL + Ollama
# Use for: RAG development, embedding generation, LLM prompt testing
# Memory: ~5 GB (Ollama Qwen 7B q4)
#
# IMPORTANT: Stop pgAdmin before running this if admin profile was active.
#            docker stop fraud_pgadmin
#
# Usage: .\scripts\dev-ai.ps1
# =============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════╗" -ForegroundColor Magenta
Write-Host "║   Fraud Detection System — AI Profile                ║" -ForegroundColor Magenta
Write-Host "║   Starting: PostgreSQL · Ollama                      ║" -ForegroundColor Magenta
Write-Host "╚══════════════════════════════════════════════════════╝" -ForegroundColor Magenta
Write-Host ""

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

# Load model name from llm.yaml
$LlmConfig = Get-Content "config\llm.yaml" | Select-String "model:" | Select-Object -First 1
$ModelName = ($LlmConfig -replace ".*model:\s*", "").Trim()
if (-not $ModelName) { $ModelName = "qwen2.5:7b-instruct-q4_K_M" }

Write-Host "Target model: $ModelName" -ForegroundColor Cyan
Write-Host ""

# Start AI profile
docker compose --profile ai up -d

Write-Host "Waiting for Ollama to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Pull model if not already downloaded
Write-Host "Checking/pulling model: $ModelName" -ForegroundColor Yellow
docker exec fraud_ollama ollama pull $ModelName

Write-Host ""
Write-Host "✅ AI infrastructure started." -ForegroundColor Green
Write-Host ""
Write-Host "  PostgreSQL  → localhost:5432" -ForegroundColor White
Write-Host "  Ollama      → http://localhost:11434" -ForegroundColor White
Write-Host "  Model       → $ModelName" -ForegroundColor White
Write-Host ""
Write-Host "Test Ollama: curl http://localhost:11434/api/tags" -ForegroundColor Gray
Write-Host ""
