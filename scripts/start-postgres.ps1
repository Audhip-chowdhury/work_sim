# Start WorkSim Postgres (Docker Compose) and wait until port 5432 accepts connections.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File .\scripts\start-postgres.ps1

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

Write-Host "Starting Postgres with docker compose..." -ForegroundColor Cyan
docker compose up -d

if ($LASTEXITCODE -ne 0) {
    Write-Host @"

Docker failed. Common causes:
  - Docker Desktop is not running (start it and wait until 'Engine running')
  - Docker is not installed

Then run this script again.
"@ -ForegroundColor Yellow
    exit 1
}

$ready = $false
for ($i = 0; $i -lt 45; $i++) {
    try {
        $t = Test-NetConnection -ComputerName 127.0.0.1 -Port 5432 -WarningAction SilentlyContinue
        if ($t.TcpTestSucceeded) { $ready = $true; break }
    } catch { }
    Start-Sleep -Seconds 1
}

if (-not $ready) {
    Write-Host "Postgres did not open port 5432 in time. Check: docker compose ps" -ForegroundColor Red
    exit 1
}

Write-Host "Postgres is ready on 127.0.0.1:5432" -ForegroundColor Green
Write-Host ""
Write-Host "Next (from the backend folder):" -ForegroundColor Cyan
Write-Host "  cd backend"
Write-Host "  alembic upgrade head"
Write-Host "  python -m app.db.seed"
