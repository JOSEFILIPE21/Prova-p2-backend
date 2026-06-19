# Sobe o ambiente de desenvolvimento completo
# Uso: .\scripts\dev.ps1

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue

Write-Host ""
venv\Scripts\python scripts\check_env.py preflight
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "Subindo banco de desenvolvimento..."
docker-compose up -d db

Write-Host "Aguardando PostgreSQL ficar pronto..."
$pronto = $false
for ($i = 1; $i -le 30; $i++) {
    $status = docker inspect --format='{{.State.Health.Status}}' produtos_db_dev 2>$null
    if ($status -eq "healthy") {
        $pronto = $true
        break
    }
    Start-Sleep -Seconds 2
}

if (-not $pronto) {
    Write-Error "O banco produtos_db_dev nao ficou healthy. Rode: docker-compose ps"
    exit 1
}

Write-Host ""
venv\Scripts\python scripts\check_env.py database
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "Aplicando migrations..."
alembic upgrade head
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "Iniciando API em http://127.0.0.1:8000/docs"
uvicorn main:app --reload
