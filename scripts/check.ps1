# Verificacoes antes de subir o ambiente
# Uso: .\scripts\check.ps1

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue

Write-Host ""
venv\Scripts\python scripts\check_env.py preflight
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "Pre-flight concluido. Pode rodar: docker-compose up -d db"
