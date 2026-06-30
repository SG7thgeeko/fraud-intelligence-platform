# =============================================================================
# dev-admin.ps1 — Start pgAdmin for database inspection
#
# Starts: PostgreSQL + pgAdmin
# Use for: Schema inspection, query debugging, migration verification
# Access: http://localhost:5050
#
# WARNING: Do NOT run simultaneously with Ollama.
#          Stop Ollama first: docker stop fraud_ollama
#
# Usage: .\scripts\dev-admin.ps1
# =============================================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════╗" -ForegroundColor Yellow
Write-Host "║   Fraud Detection System — Admin Profile             ║" -ForegroundColor Yellow
Write-Host "║   Starting: PostgreSQL · pgAdmin                     ║" -ForegroundColor Yellow
Write-Host "╚══════════════════════════════════════════════════════╝" -ForegroundColor Yellow
Write-Host ""

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

# Check if Ollama is running — warn if so
$OllamaRunning = docker ps --filter "name=fraud_ollama" --filter "status=running" -q 2>$null
if ($OllamaRunning) {
    Write-Host "⚠️  WARNING: Ollama is currently running." -ForegroundColor Red
    Write-Host "   Running pgAdmin + Ollama simultaneously may exhaust your 16 GB RAM." -ForegroundColor Red
    $Confirm = Read-Host "   Continue anyway? (y/N)"
    if ($Confirm -ne "y") {
        Write-Host "Stopping. Run: docker stop fraud_ollama — then retry." -ForegroundColor Gray
        exit 0
    }
}

docker compose --profile admin up -d

Write-Host ""
Write-Host "✅ Admin profile started." -ForegroundColor Green
Write-Host ""
Write-Host "  pgAdmin  → http://localhost:5050" -ForegroundColor White
Write-Host "  Login with credentials from .env (PGADMIN_DEFAULT_EMAIL / PASSWORD)" -ForegroundColor Gray
Write-Host "  The PostgreSQL server is pre-configured (fraud_postgres)" -ForegroundColor Gray
Write-Host ""
